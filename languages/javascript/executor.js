/**
 * MPLab JavaScript execution module (Group 5).
 * Reads one JSON request from stdin, runs Node.js, writes one API_SPEC §2 response to stdout, exits 0.
 *
 * Student code runs inside Docker (node:22-alpine) like the C++ / Ruby modules:
 * no network, 256 MB memory, 1 CPU, read-only filesystem.
 * For local testing without Docker set MPLAB_JS_SANDBOX=host (NOT for the VM, network is open).
 */
const { spawn, spawnSync } = require("child_process");
const crypto = require("crypto");
const fs = require("fs");
const os = require("os");
const path = require("path");

const OUTPUT_LIMIT_BYTES = 64 * 1024;
const COMPILE_LIMIT_MS = 10_000;
const RUN_LIMIT_MS = 5_000;
const MEMORY_LIMIT_MB = 256;
const NODE_BIN = process.execPath;
const DOCKER_IMAGE = "node:22-alpine";
// nobody/nogroup — same idea as languages/ruby (not the host uid, even if controller runs as root)
const DOCKER_RUN_AS_USER = "65534:65534";

function response(status, stdout = "", stderr = "", exitCode = null, executionTimeMs = null) {
  return { status, stdout, stderr, exit_code: exitCode, execution_time_ms: executionTimeMs };
}

function readStdin() {
  return new Promise((resolve, reject) => {
    let data = "";
    process.stdin.setEncoding("utf8");
    process.stdin.on("data", (chunk) => {
      data += chunk;
    });
    process.stdin.on("end", () => resolve(data));
    process.stdin.on("error", reject);
  });
}

// keeps the first 64 KB and drops the rest, so a program that prints a lot
// still finishes normally (spawnSync used to kill it with ENOBUFS -> runtime_error)
function makeCollector() {
  const chunks = [];
  let size = 0;
  return {
    push(buf) {
      if (size >= OUTPUT_LIMIT_BYTES) return;
      const part = buf.subarray(0, OUTPUT_LIMIT_BYTES - size);
      chunks.push(part);
      size += part.length;
    },
    text() {
      const buf = Buffer.concat(chunks);
      let end = Math.min(buf.length, OUTPUT_LIMIT_BYTES);
      while (end > 0 && (buf[end - 1] & 0xc0) === 0x80) end--;
      return buf.subarray(0, end).toString("utf8");
    },
  };
}

// student code shouldn't see the host's env vars (also FORCE_COLOR from a terminal
// made console.log print colour codes)
function cleanEnv() {
  const env = { PATH: process.env.PATH || "", NODE_DISABLE_COLORS: "1", NO_COLOR: "1" };
  if (process.env.SystemRoot) env.SystemRoot = process.env.SystemRoot; // windows needs it
  return env;
}

function runProcess(cmd, args, stdinText, timeLimitMs, onTimeout) {
  return new Promise((resolve) => {
    const start = Date.now();
    const out = makeCollector();
    const err = makeCollector();
    let timedOut = false;
    let done = false;

    // docker CLI needs the normal env to find its config, the container doesn't get it anyway
    const env = cmd === "docker" ? process.env : cleanEnv();
    const child = spawn(cmd, args, { stdio: ["pipe", "pipe", "pipe"], env, windowsHide: true });

    const timer = setTimeout(() => {
      timedOut = true;
      if (onTimeout) onTimeout();
      child.kill("SIGKILL");
    }, timeLimitMs);

    child.stdout.on("data", (b) => out.push(b));
    child.stderr.on("data", (b) => err.push(b));

    child.on("error", (e) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      resolve({ spawnError: e });
    });

    child.on("close", (code, signal) => {
      if (done) return;
      done = true;
      clearTimeout(timer);
      resolve({ timedOut, stdout: out.text(), stderr: err.text(), code, signal, elapsed: Date.now() - start });
    });

    child.stdin.on("error", () => {}); // program may exit without reading stdin
    child.stdin.end(stdinText || "");
  });
}

function dockerDaemonReady() {
  const probe = spawnSync("docker", ["info"], { stdio: "ignore", windowsHide: true });
  return !probe.error && probe.status === 0;
}

function isDockerClientFailure(run) {
  if (run.spawnError) return true;
  const msg = (run.stderr || "").toLowerCase();
  return (
    msg.includes("cannot connect to the docker daemon") ||
    msg.includes("is the docker daemon running") ||
    msg.includes("docker daemon is not running")
  );
}

// same flags as languages/cpp/executor.py
function dockerArgs(name, dir) {
  const user = typeof process.getuid === "function" ? DOCKER_RUN_AS_USER : "node";
  return [
    "run", "--rm", "-i",
    "--init", // tini as PID 1 so busybox timeout can SIGKILL the node process (not ignored on PID 1)
    "--name", name,
    "--network", "none",
    `--memory=${MEMORY_LIMIT_MB}m`,
    `--memory-swap=${MEMORY_LIMIT_MB}m`,
    "--cpus=1",
    "--pids-limit=64",
    "--read-only",
    "--tmpfs", "/tmp:rw,noexec,nosuid,size=16m",
    "--cap-drop=ALL",
    "--security-opt=no-new-privileges",
    "--user", user,
    "-v", `${dir}:/code:ro`,
    "-w", "/code",
    DOCKER_IMAGE,
    // busybox timeout caps student CPU time; execution_time_ms still includes docker run overhead
    "timeout", "-s", "KILL", String(RUN_LIMIT_MS / 1000),
    "node", `--max-old-space-size=${MEMORY_LIMIT_MB}`, "main.js",
  ];
}

async function runInDocker(dir, stdinText) {
  if (!dockerDaemonReady()) {
    return { internal: "docker is not available" };
  }
  const name = `mplab-js-${crypto.randomBytes(6).toString("hex")}`;
  // outer limit is just a safety net in case docker hangs
  const run = await runProcess("docker", dockerArgs(name, dir), stdinText, RUN_LIMIT_MS + 5_000, () => {
    spawnSync("docker", ["kill", name], { stdio: "ignore", windowsHide: true });
  });
  if (run.spawnError) {
    return { internal: "docker not found" };
  }
  if (isDockerClientFailure(run)) {
    return { internal: "docker is not available" };
  }
  if (run.code === 125) {
    process.stderr.write(`[js-module] docker failed: ${run.stderr}\n`);
    return { internal: "docker failed to start the container" };
  }
  // busybox timeout kills node with SIGKILL -> exit 137
  if (run.code === 137 && run.elapsed >= RUN_LIMIT_MS) {
    run.timedOut = true;
  }
  return run;
}

function runOnHost(dir, file, stdinText) {
  // local testing only: can read its own folder, no child processes, network NOT blocked
  return runProcess(
    NODE_BIN,
    ["--permission", `--allow-fs-read=${dir}`, `--max-old-space-size=${MEMORY_LIMIT_MB}`, file],
    stdinText,
    RUN_LIMIT_MS
  );
}

// stack traces show the temp folder, students only need main.js
function cleanPaths(text, file) {
  return (text || "").split(file).join("main.js").split("/code/main.js").join("main.js");
}

async function execute(request) {
  if (!request || typeof request !== "object") {
    return response("internal_error", "", "MPLab javascript module: malformed request");
  }

  if (request.language !== "javascript") {
    return response("unsupported_language");
  }

  const sourceCode = request.source_code;
  const stdinText = request.stdin;
  if (typeof sourceCode !== "string" || typeof stdinText !== "string") {
    return response("internal_error", "", "MPLab javascript module: source_code and stdin must be strings");
  }

  let dir;
  try {
    // realpath so host-mode --allow-fs-read matches where Node resolves main.js (macOS /private/var)
    dir = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "mplab-js-")));
    const file = path.join(dir, "main.js");
    fs.writeFileSync(file, sourceCode, "utf8");
    fs.chmodSync(dir, 0o755); // so the container user can read it on linux
    fs.chmodSync(file, 0o644);

    // syntax check only parses the file, it never runs student code
    const syntax = await runProcess(NODE_BIN, ["--check", file], "", COMPILE_LIMIT_MS);
    if (syntax.spawnError) {
      return response("internal_error", "", `MPLab javascript module: ${syntax.spawnError.message}`);
    }
    if (syntax.timedOut) {
      return response("compile_error", "", "Syntax check exceeded time limit");
    }
    if (syntax.code !== 0) {
      return response("compile_error", "", cleanPaths(syntax.stderr, file) || "JavaScript syntax error");
    }

    const useHost = (process.env.MPLAB_JS_SANDBOX || "").toLowerCase() === "host";
    const run = useHost ? await runOnHost(dir, file, stdinText) : await runInDocker(dir, stdinText);

    if (run.internal) {
      return response("internal_error", "", `MPLab javascript module: ${run.internal}`);
    }
    if (run.spawnError) {
      return response("internal_error", "", `MPLab javascript module: ${run.spawnError.message}`);
    }

    const stderr = cleanPaths(run.stderr, file);

    if (run.timedOut) {
      return response("timeout", run.stdout, stderr, null, RUN_LIMIT_MS);
    }
    if (run.code === 0) {
      return response("success", run.stdout, stderr, 0, run.elapsed);
    }

    // killed by a signal -> no exit code, use 128 + signal number like a shell
    let exitCode = run.code;
    if (exitCode == null) {
      const num = os.constants.signals[run.signal];
      exitCode = num ? 128 + num : 1;
    }
    return response("runtime_error", run.stdout, stderr, exitCode, run.elapsed);
  } catch (err) {
    return response("internal_error", "", `MPLab javascript module: ${err.message}`);
  } finally {
    if (dir) {
      try {
        fs.rmSync(dir, { recursive: true, force: true });
      } catch {
        /* ignore cleanup errors */
      }
    }
  }
}

readStdin()
  .then(async (raw) => {
    let request;
    try {
      request = JSON.parse(raw);
    } catch {
      request = null;
    }
    const body = await execute(request);
    emitResponse(body);
  })
  .catch((err) => {
    emitResponse(response("internal_error", "", `MPLab javascript module: ${err.message}`));
  });

// process.stdout.write can truncate near 64 KB if we exit before the stream drains
function emitResponse(body) {
  fs.writeSync(1, `${JSON.stringify(body)}\n`);
  process.exit(0);
}
