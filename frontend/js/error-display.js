// Shared error display (Week 7, with Group 8). The playground, the code panel and the
// Exercises/Lecturer pages all use this, so the same error looks the same everywhere.
// Group 8's describeExecution() supplies the title and message, parseDiagnostics() the line numbers.
import { h } from "./dom.js";
import { describeExecution, parseDiagnostics } from "./diagnostics.js";

const MAX_LINES_SHOWN = 5;

/**
 * Everything a page needs to know about a failed run.
 * @returns {{ summary: object|null, diagnostics: object[], errorOutput: string }}
 */
export function explainResult(result, languageId) {
  const summary = describeExecution(result, languageId);
  const errorOutput = typeof result?.stderr === "string" && result.stderr.trim() ? result.stderr : "";
  const diagnostics = parseDiagnostics(errorOutput);
  // Group 8 knows some formats (e.g. PHP) that the line patterns miss.
  if (!diagnostics.length && summary?.line > 0) {
    diagnostics.push({ line: summary.line, column: null, text: summary.message, kind: "error" });
  }
  return { summary, diagnostics, errorOutput };
}

/** Lines worth highlighting in the editor. Stack-trace lines only matter for runtime errors. */
export function linesToHighlight(diagnostics, status) {
  return diagnostics.filter((diagnostic) => diagnostic.kind !== "trace" || status === "runtime_error");
}

/**
 * Red box with the error title, message and line numbers, or null when the run was fine.
 * With onGoToLine(line, column) the lines are buttons, without it they are plain text.
 */
export function errorSummary(result, languageId, { onGoToLine } = {}) {
  const { summary, diagnostics } = explainResult(result, languageId);
  if (!summary) return null;

  const message = summary.message !== summary.title ? summary.message : result.message;
  const lineItems = diagnostics.slice(0, MAX_LINES_SHOWN).map((diagnostic) => {
    const content = [h("span.diag-line", "Line " + diagnostic.line), h("span.diag-text", diagnostic.text)];
    return h("li", onGoToLine
      ? h("button.diag", {
          type: "button",
          title: "Go to this line in the editor",
          onclick: () => onGoToLine(diagnostic.line, diagnostic.column),
        }, content)
      : h("div.diag.static", content));
  });

  return h("div.error-summary",
    h("strong", summary.title),
    message ? h("p", message) : null,
    lineItems.length ? h("ul.diag-list", lineItems) : null);
}
