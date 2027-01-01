// Bits of UI shared by the Exercises and Lecturer pages (aligned with Group 6's schema).
import { h } from "../../js/dom.js";
import { languageById } from "../../js/languages.js";
import { errorSummary } from "../../js/error-display.js";
import { badge, button, table } from "../../js/ui.js";

/** Group 6 sends true/false or 1/0 (SQLite), older demo data used `hidden`. */
export const isHiddenResult = (result) =>
  result.visible_to_student === false || result.visible_to_student === 0 || Boolean(result.hidden);

/**
 * What a submission's result means to the user. Group 6's overall_status only says
 * graded / compile_error / not_tested, so passed / partial / failed come from the counts.
 */
export function submissionOutcome(submission) {
  if (submission.overall_status === "compile_error") return "compile_error";
  const results = submission.results || [];
  const total = submission.total ?? results.length;
  if (submission.overall_status === "not_tested" || !total) return "not_tested";
  const passed = submission.passed ?? results.filter((result) => result.passed).length;
  if (passed === total) return "passed";
  return passed > 0 ? "partial" : "failed";
}

/**
 * The error text of one test. Group 5 may send only `message` (the first line of the error)
 * without stderr. That text is only an error when the run itself failed (not for a wrong answer),
 * and for a hidden test it is a fixed sentence that explains nothing.
 */
export function resultErrorText(result) {
  if (!result) return "";
  if (result.stderr) return result.stderr;
  const runFailed = !["success", undefined, null].includes(result.execute_status);
  return (runFailed && !isHiddenResult(result) && result.message) || "";
}

/**
 * Group 8's error explanation for a submission: the compile error, or the first test that crashed
 * or timed out. Hidden tests are skipped for students because the error text can reveal the input.
 */
export function submissionErrorSummary(submission, { showHidden = false, onGoToLine } = {}) {
  const results = submission.results || [];
  const failedResult = results.find((result) =>
    !["success", undefined, null].includes(result.execute_status) && (showHidden || !isHiddenResult(result)));
  if (submission.overall_status === "compile_error") {
    const stderr = submission.compile_stderr || resultErrorText(failedResult);
    return errorSummary({ status: "compile_error", stderr }, submission.language, { onGoToLine });
  }
  if (!failedResult) return null;
  return errorSummary({ ...failedResult, status: failedResult.execute_status, stderr: resultErrorText(failedResult) }, submission.language, { onGoToLine });
}

export function languageBadge(id) {
  if (!id) return h("span.pill.lang-pill", "Any language");
  return h("span.pill.lang-pill", languageById(id).name);
}

export function difficultyBadge(difficulty) {
  const tone = { Easy: "ok", Medium: "warn", Hard: "bad" }[difficulty] || "muted";
  return difficulty ? badge(difficulty, tone) : null;
}

export function formatDate(isoTimestamp) {
  if (!isoTimestamp) return "";
  const date = new Date(isoTimestamp);
  return date.toLocaleDateString(undefined, { day: "numeric", month: "short" }) + ", " +
    date.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit", hour12: false });
}

/** Concise verdict badge for a submission (works with both summary rows and full results). */
export function submissionStatusBadge(submission, { short: isShort = false } = {}) {
  if (!submission) return badge("Not attempted", "muted");
  const status = submission.overall_status;
  if (status === "compile_error") return badge("Compile error", "warn");
  if (status === "not_tested") return badge("Not tested", "muted");

  const results = submission.results || [];
  const total = submission.total ?? results.length;
  const passed = submission.passed ?? results.filter((result) => result.passed).length;

  if (!total) return badge("Not tested", "muted");
  if (results.some((result) => (result.execute_status ?? result.status) === "compile_error")) return badge("Compile error", "warn");
  if (passed === 0 && (status === "runtime_error" || results.some((result) => (result.execute_status ?? result.status) === "runtime_error"))) {
    return badge("Runtime error", "bad");
  }
  if (passed === 0 && (status === "timeout" || results.some((result) => (result.execute_status ?? result.status) === "timeout"))) {
    return badge("Timeout", "warn");
  }
  const tone = passed === total ? "ok" : passed > 0 ? "warn" : "bad";
  return badge(isShort ? `${passed}/${total}` : `${passed}/${total} passed`, tone);
}

/** Inline per-test pills shown under the Latest submission strip ("Test 1 ✓", "Test 5 ✗ timeout"). */
export function testPills(results) {
  return h("div.test-pills", ...(results || []).map((result, index) => {
    const testNumber = result.test_index ?? (index + 1);
    if (result.passed) return badge(`Test ${testNumber} ✓`, "ok");
    const executionStatus = result.execute_status ?? result.status;
    const reason = executionStatus && executionStatus !== "success" ? " " + executionStatus.replace(/_/g, " ") : "";
    return badge(`Test ${testNumber} ✗${reason}`, "bad");
  }));
}

/** Yellow strip shown while the pages run on demo data. */
export function demoBanner(onReset) {
  return h("div.demo-banner", { role: "note" },
    h("strong", "Demo data. "),
    "The questions and submissions backend is not connected, so everything here is saved in this browser only.",
    onReset ? button("Reset demo data", { variant: "ghost", onClick: onReset }) : null);
}

/** One row per test case. Hidden tests only show pass/fail unless showHidden is true (lecturer). */
export function resultsTable(results, { showHidden = false } = {}) {
  const verdict = (result) => {
    const executionStatus = result.execute_status ?? result.status;
    if (result.mock) return badge("Mock", "muted");
    if (result.passed) return badge("Pass", "ok");
    if (executionStatus === "timeout") return badge("Timeout", "bad");
    if (executionStatus === "compile_error") return badge("Compile error", "warn");
    if (executionStatus === "runtime_error") return badge("Runtime error", "bad");
    return badge("Fail", "bad");
  };
  const isConcealed = (result) => isHiddenResult(result) && !showHidden;
  // null means the backend didn't send the value, which is not the same as an empty one.
  const codeCell = (text, extraClass = "") => (text == null
    ? h("span.muted", "Not provided")
    : h("pre.cell-pre" + extraClass, text === "" ? "(empty)" : String(text)));

  return table({
    columns: [
      { key: "n", label: "Test", render: (result) => String(result.test_index ?? result.n) },
      { key: "input", label: "Input", render: (result) => (isConcealed(result) ? h("span.muted", "Hidden test") : codeCell(result.stdin ?? result.input)) },
      { key: "expected", label: "Expected", render: (result) => (isConcealed(result) ? h("span.muted", "–") : codeCell(result.expected_stdout ?? result.expected_output)) },
      {
        key: "got", label: "Actual",
        render: (result) => {
          const actualOutput = result.actual_stdout ?? result.stdout;
          const errorOutput = resultErrorText(result);
          if (isConcealed(result)) return h("span.muted", "–");
          if (actualOutput == null && !errorOutput) return codeCell(null);
          return codeCell([actualOutput, errorOutput].filter(Boolean).join("\n"), result.passed ? "" : ".bad");
        },
      },
      { key: "verdict", label: "Result", render: (result) => verdict(result) },
    ],
    rows: (results || []).map((result, index) => ({ ...result, n: index + 1 })),
    empty: "This exercise has no test cases yet.",
  });
}
