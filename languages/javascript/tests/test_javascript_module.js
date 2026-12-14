// Tests for the JavaScript module (Group 5)
// run from repo root:
//   node --test languages/javascript/tests/test_javascript_module.js
//
// uses Docker if it's installed, otherwise runs with MPLAB_JS_SANDBOX=host
// (network test is skipped then)

const { test } = require("node:test");
const assert = require("node:assert");
const { spawnSync } = require("child_process");
const path = require("path");

const REPO_ROOT = path.join(__dirname, "..", "..", "..");
const LAUNCHER = path.join(REPO_ROOT, "languages", "javascript", "execute");

const dockerCheck = spawnSync("docker", ["info"]);
const HAS_DOCKER = !dockerCheck.error && dockerCheck.status === 0;
const env = { ...process.env };
if (!HAS_DOCKER && !env.MPLAB_JS_SANDBOX) env.MPLAB_JS_SANDBOX = "host";

function sendRaw(raw) {
  // launcher is a sh script, on windows it needs git bash's sh
  const cmd = process.platform === "win32" ? "sh" : LAUNCHER;
  const args = process.platform === "win32" ? [LAUNCHER] : [];
  const r = spawnSync(cmd, args, {
    input: raw,
    cwd: REPO_ROOT,
    env,
    encoding: "utf8",
    timeout: 30000,
    // JSON envelope is larger than 64 KB when stdout is clipped to 64 KB
    maxBuffer: 10 * 1024 * 1024,
  });
  assert.strictEqual(r.status, 0, "module should always exit 0");
  return JSON.parse(r.stdout);
}

function run(code, stdin = "") {
  return sendRaw(JSON.stringify({ language: "javascript", source_code: code, stdin }));
}

console.log(`sandbox: ${HAS_DOCKER ? "docker" : "host"}`);

test("console.log(1) -> success", () => {
  const r = run("console.log(1)");
  assert.strictEqual(r.status, "success");
  assert.strictEqual(r.stdout, "1\n");
  assert.strictEqual(r.exit_code, 0);
});

test("syntax {{{ -> compile_error", () => {
  const r = run("syntax {{{");
  assert.strictEqual(r.status, "compile_error");
  assert.strictEqual(r.exit_code, null);
  assert.strictEqual(r.execution_time_ms, null);
});

test("while(true){} -> timeout (5000 ms)", () => {
  const r = run("while(true){}");
  assert.strictEqual(r.status, "timeout");
  assert.strictEqual(r.exit_code, null);
  assert.strictEqual(r.execution_time_ms, 5000);
});

test("busy-wait ~7s -> timeout (5000 ms)", { skip: !HAS_DOCKER && "no docker" }, () => {
  const r = run("const t=Date.now();while(Date.now()-t<7000){}console.log('done')");
  assert.strictEqual(r.status, "timeout");
  assert.strictEqual(r.exit_code, null);
  assert.strictEqual(r.execution_time_ms, 5000);
  assert.strictEqual(r.stdout, "");
});

test('throw new Error("x") -> runtime_error', () => {
  const r = run('throw new Error("x")');
  assert.strictEqual(r.status, "runtime_error");
  assert.strictEqual(r.exit_code, 1);
});

test("process.exit(3) keeps exit code 3", () => {
  const r = run("process.exit(3)");
  assert.strictEqual(r.status, "runtime_error");
  assert.strictEqual(r.exit_code, 3);
});

test("reads stdin", () => {
  const r = run('console.log(require("fs").readFileSync(0, "utf8").trim())', "hello");
  assert.strictEqual(r.stdout, "hello\n");
});

test("utf-8 stdout (café) is not corrupted", () => {
  const r = run('process.stdout.write("café")');
  assert.strictEqual(r.status, "success");
  assert.strictEqual(r.stdout, "café");
});

test("output over 64 KB is cut, still success", () => {
  const r = run('console.log("x".repeat(200000))');
  assert.strictEqual(r.status, "success");
  assert.ok(r.stdout.length <= 64 * 1024);
});

test("network is blocked", { skip: !HAS_DOCKER && "no docker" }, () => {
  const r = run(
    'require("net").createConnection(443,"1.1.1.1").on("error",()=>console.log("blocked")).on("connect",()=>console.log("open"))'
  );
  assert.strictEqual(r.stdout, "blocked\n");
});

test("wrong language -> unsupported_language", () => {
  const r = sendRaw(JSON.stringify({ language: "python", source_code: "print(1)", stdin: "" }));
  assert.strictEqual(r.status, "unsupported_language");
});

test("bad json -> internal_error", () => {
  const r = sendRaw("not json");
  assert.strictEqual(r.status, "internal_error");
});
