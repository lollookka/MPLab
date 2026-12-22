// Extracts line numbers from compiler / interpreter output so the editor can highlight them.
// Patterns cover the formats of all ten MPLab toolchains; Group 8 (error reporting) can extend this list.

const FILE_LINE =
  /(?:^|[\s"'(])[\w./\\-]*\.(?:java|c|cc|cpp|cxx|h|hpp|go|rb|php|hs|pl|pro|js|mjs|py)[:(](\d+)(?:[:,](\d+))?/;

const PATTERNS = [
  FILE_LINE,                         // javac, gcc/g++, go, ghc, ruby, node, swipl, java stack traces
  /File "[^"]*", line (\d+)/,        // CPython tracebacks
  /\bon line (\d+)/,                 // PHP
];

const EXECUTION_LABELS = {
  compile_error: "Compilation or syntax error",
  runtime_error: "Runtime error",
  timeout: "Time limit exceeded",
  unsupported_language: "Unsupported language",
  internal_error: "Execution unavailable",
};

/**
 * @param {string} text  stderr of a run
 * @returns {{line:number, column:number|null, text:string, kind:'error'|'warning'|'trace'}[]}
 */
export function parseDiagnostics(text) {
  if (typeof text !== "string" || !text) return [];
  const seen = new Set();
  const out = [];
  for (const raw of text.split("\n")) {
    const line = raw.trimEnd();
    for (const re of PATTERNS) {
      const m = re.exec(line);
      if (!m) continue;
      const n = parseInt(m[1], 10);
      if (!Number.isFinite(n) || n <= 0) break;
      // Skip frames from the language runtime itself (e.g. java.base/...Scanner.java:977).
      if (/\bjava\.base\/|\/usr\/lib|node:internal/.test(line)) break;
      const key = n + "|" + line;
      if (!seen.has(key)) {
        seen.add(key);
        const isTrace = /^\s*(?:at\s|File "|#\d+\s|thrown in\s)/.test(raw);
        const kind = isTrace ? "trace" : /warning/i.test(line) ? "warning" : "error";
        out.push({ line: n, column: m[2] ? parseInt(m[2], 10) : null, text: line.trim(), kind });
      }
      break;
    }
  }
  return out;
}

/**
 * Turns an API execution response into a short summary for the editor (Group 8, PR #4).
 * Mirrors services/diagnostics/describe-execution.mjs inside frontend/ so static deployments
 * rooted at frontend/ (e.g. nginx root /srv/mplab/frontend) load it without 404s.
 *
 * @param {{status?: string, stderr?: string}|null|undefined} result
 * @param {string} [language]
 * @returns {{title:string, message:string, line:number|null, details:string}|null}
 */
export function describeExecution(result, language) {
  if (!result || !Object.hasOwn(EXECUTION_LABELS, result.status)) return null;

  const details = typeof result.stderr === "string" ? result.stderr.trim() : "";
  const firstLine = details.split(/\r?\n/, 1)[0];
  const phpError = language === "php" &&
    (result.status === "compile_error" || result.status === "runtime_error")
    ? /^(?:PHP )?(?:Parse error|Fatal error): (.*) in main\.php(?: on line |:)(\d+)$/.exec(firstLine)
    : null;

  return {
    title: EXECUTION_LABELS[result.status],
    message: phpError?.[1] ?? (firstLine || EXECUTION_LABELS[result.status]),
    line: phpError ? Number(phpError[2]) : null,
    details,
  };
}
