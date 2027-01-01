// Run from the repository root:  node --test frontend/tests/frontend.test.mjs
// Covers the parts that work without a browser: error explanations, submission outcomes,
// and the data layer against answers shaped like Group 4's and Group 6's contracts.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";

globalThis.window = { MPLAB_ENV: {} };
globalThis.location = { search: "", hash: "" };
globalThis.localStorage = {
  entries: new Map(),
  getItem(key) { return this.entries.get(key) ?? null; },
  setItem(key, value) { this.entries.set(key, String(value)); },
  removeItem(key) { this.entries.delete(key); },
};

const { explainResult, linesToHighlight } = await import("../js/error-display.js");
const { isHiddenResult, resultErrorText, submissionOutcome } = await import("../pages/shared/results.js");

let requests = [];
/** Makes fetch() answer with answers["GET /questions"] = [httpStatus, body]. */
function mockBackend(answers) {
  globalThis.fetch = async (url, { method, body }) => {
    const path = url.replace("/api", "");
    requests.push({ method, path, body: body && JSON.parse(body) });
    const [status, answer] = answers[`${method} ${path}`] ?? [404, { message: "not found" }];
    return { ok: status < 400, status, json: async () => answer };
  };
}

// data.js remembers its mode, so every test loads its own copy.
let copyNumber = 0;
const loadDataLayer = () => import(`../pages/shared/data.js?copy=${++copyNumber}`);

beforeEach(() => {
  requests = [];
  localStorage.entries.clear();
});

test("a Java compile error gets a title, a message and a line", () => {
  const { summary, diagnostics } = explainResult(
    { status: "compile_error", stderr: "Main.java:3: error: ';' expected\n        int x = 1\n" }, "java");
  assert.equal(summary.title, "Compilation or syntax error");
  assert.equal(diagnostics[0].line, 3);
});

test("a PHP error uses the line found by Group 8", () => {
  const { diagnostics } = explainResult(
    { status: "runtime_error", stderr: "PHP Fatal error: Uncaught Exception: boom in main.php:7" }, "php");
  assert.equal(diagnostics.length, 1);
  assert.equal(diagnostics[0].line, 7);
});

test("a successful run has nothing to explain, even with no stderr field", () => {
  assert.deepEqual(explainResult({ status: "success" }, "java"), { summary: null, diagnostics: [], errorOutput: "" });
});

test("stack-trace lines are only highlighted for runtime errors", () => {
  const traceLine = [{ line: 5, kind: "trace" }];
  assert.equal(linesToHighlight(traceLine, "runtime_error").length, 1);
  assert.equal(linesToHighlight(traceLine, "compile_error").length, 0);
});

test("the outcome comes from the counts, because Group 6 only says graded", () => {
  const graded = { overall_status: "graded", total: 3 };
  assert.equal(submissionOutcome({ ...graded, passed: 3 }), "passed");
  assert.equal(submissionOutcome({ ...graded, passed: 1 }), "partial");
  assert.equal(submissionOutcome({ ...graded, passed: 0 }), "failed");
  assert.equal(submissionOutcome({ overall_status: "compile_error", passed: 0, total: 3 }), "compile_error");
  assert.equal(submissionOutcome({ overall_status: "not_tested", passed: null, total: null }), "not_tested");
});

test("hidden results are recognised as false and as SQLite's 0", () => {
  assert.equal(isHiddenResult({ visible_to_student: false }), true);
  assert.equal(isHiddenResult({ visible_to_student: 0 }), true);
  assert.equal(isHiddenResult({ visible_to_student: true }), false);
});

test("the error text falls back to Group 5's message, but not for wrong answers or hidden tests", () => {
  const crashed = { execute_status: "compile_error", stderr: null, message: "Main.java:3: error: ';' expected" };
  assert.equal(resultErrorText(crashed), crashed.message);
  assert.equal(resultErrorText({ ...crashed, stderr: "full error" }), "full error");
  assert.equal(resultErrorText({ ...crashed, visible_to_student: false }), "");
  assert.equal(resultErrorText({ execute_status: "success", passed: false, message: "Wrong answer" }), "");
  assert.equal(resultErrorText(undefined), "");
});

test("no questions endpoint: demo mode", async () => {
  mockBackend({});
  assert.equal(await (await loadDataLayer()).dataMode(), "demo");
});

test("a failing backend shows its error instead of demo data", async () => {
  mockBackend({ "GET /questions": [503, { status: "error", message: "database is locked" }] });
  const dataLayer = await loadDataLayer();
  assert.equal(await dataLayer.dataMode(), "api");
  const response = await dataLayer.listQuestions();
  assert.equal(response.ok, false);
  assert.equal(response.error, "database is locked");
});

test("Group 6's { submission } wrapper is unpacked and the body has the agreed fields", async () => {
  mockBackend({
    "GET /questions": [200, { questions: [] }],
    "POST /submissions": [201, { status: "ok", submission: { id: 42, overall_status: "graded" } }],
  });
  const dataLayer = await loadDataLayer();
  const response = await dataLayer.submitSolution({ exercise: { id: 7 }, student_id: "S1", language: "go", source_code: "x" });
  assert.equal(response.data.id, 42);
  assert.deepEqual(requests.at(-1).body, { student_id: "S1", question_id: 7, language: "go", source_code: "x" });
});

test("Group 4's validation errors reach the page", async () => {
  const errors = [{ field: "test_cases[1].is_hidden", message: "must be a boolean" }];
  mockBackend({ "GET /questions": [200, { questions: [] }], "POST /questions": [400, { message: "Validation failed", errors }] });
  const response = await (await loadDataLayer()).saveQuestion({ title: "t", description: "d", language: "c", max_mark: 1, test_cases: [] });
  assert.equal(response.ok, false);
  assert.deepEqual(response.data.errors, errors);
});

test("demo mode uses Group 6's status names and keeps hidden tests hidden", async () => {
  mockBackend({ "POST /execute": [200, { status: "runtime_error", stdout: "", stderr: "secret input", exit_code: 1 }] });
  const dataLayer = await loadDataLayer();
  const { data: submission } = await dataLayer.submitSolution({ exercise: { id: 1 }, student_id: "S1", language: "java", source_code: "x" });
  assert.equal(submission.overall_status, "graded");
  const hiddenResult = submission.results.find((result) => !result.visible_to_student);
  assert.equal(hiddenResult.stdin, null);
  assert.equal(hiddenResult.stderr, "");
});
