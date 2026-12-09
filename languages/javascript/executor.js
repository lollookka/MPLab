/**
 * MPLab JavaScript execution module (Group 5).
 * Reads one JSON request from stdin, runs Node.js, writes one API_SPEC §2 response to stdout, exits 0.
 */
const { spawnSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const OUTPUT_LIMIT_BYTES = 64 * 1024;
const COMPILE_LIMIT_MS = 10_000;
const RUN_LIMIT_MS = 5_000;
const NODE_BIN = process.execPath;

function response(status, stdout = "", stderr = "", exitCode = null, executionTimeMs = null) {
  return { status, stdout, stderr, exit_code: exitCode, execution_time_ms: executionTimeMs };
}

function clip(text) {
  if (typeof text !== "string") return "";
  const buf = Buffer.from(text, "utf8");
  if (buf.length <= OUTPUT_LIMIT_BYTES) return text;
  return buf.subarray(0, OUTPUT_LIMIT_BYTES).toString("utf8");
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

function runNode(args, stdinText, timeLimitMs) {
  const start = Date.now();
  const result = spawnSync(NODE_BIN, args, {
    input: stdinText || "",
    encoding: "utf8",
    maxBuffer: OUTPUT_LIMIT_BYTES * 2,
    timeout: timeLimitMs,
    env: {
      ...process.env,
      NODE_OPTIONS: `${process.env.NODE_OPTIONS || ""} --max-old-space-size=256`.trim(),
    },
  });
  const elapsed = Date.now() - start;

  if (result.error && result.error.code === "ETIMEDOUT") {
    return {
      timedOut: true,
      stdout: clip(result.stdout || ""),
      stderr: clip(result.stderr || ""),
      status: null,
      elapsed,
    };
  }

  return {
    timedOut: false,
    stdout: clip(result.stdout || ""),
    stderr: clip(
      result.stderr || (result.error ? String(result.error.message) : "")
    ),
    status: result.status,
    elapsed,
  };
}

function isSyntaxFailure(stderr, exitStatus) {
  if (exitStatus === 0) return false;
  const s = (stderr || "").toLowerCase();
  return s.includes("syntaxerror") || s.includes("syntax error");
}

function execute(request) {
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
    dir = fs.mkdtempSync(path.join(os.tmpdir(), "mplab-js-"));
    const file = path.join(dir, "main.js");
    fs.writeFileSync(file, sourceCode, "utf8");

    const syntax = runNode(["--check", file], "", COMPILE_LIMIT_MS);
    if (syntax.timedOut) {
      return response(
        "compile_error",
        "",
        syntax.stderr || "Syntax check exceeded time limit",
        null,
        null
      );
    }
    if (syntax.status !== 0) {
      return response(
        "compile_error",
        "",
        syntax.stderr || "JavaScript syntax error",
        null,
        null
      );
    }

    const run = runNode([file], stdinText, RUN_LIMIT_MS);
    if (run.timedOut) {
      return response("timeout", run.stdout, run.stderr || "", null, RUN_LIMIT_MS);
    }

    if (run.status === 0) {
      return response("success", run.stdout, run.stderr, 0, run.elapsed);
    }

    const stderr = run.stderr || "";
    if (isSyntaxFailure(stderr, run.status)) {
      return response("compile_error", "", stderr, null, null);
    }

    return response(
      "runtime_error",
      run.stdout,
      stderr,
      run.status == null ? 1 : run.status,
      run.elapsed
    );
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
  .then((raw) => {
    let request;
    try {
      request = JSON.parse(raw);
    } catch {
      request = null;
    }
    const body = execute(request);
    process.stdout.write(`${JSON.stringify(body)}\n`);
    process.exit(0);
  })
  .catch((err) => {
    const body = response("internal_error", "", `MPLab javascript module: ${err.message}`);
    process.stdout.write(`${JSON.stringify(body)}\n`);
    process.exit(0);
  });