// Extracts line numbers from compiler / interpreter output so the editor can highlight them.
// Patterns cover the formats of all ten MPLab toolchains; Group 8 (error reporting) can extend this list.

const FILE_LINE =
  /(?:^|[\s"'(])[\w./\\-]*\.(?:java|c|cc|cpp|cxx|h|hpp|go|rb|php|hs|pl|pro|js|mjs|py)[:(](\d+)(?:[:,](\d+))?/;

const PATTERNS = [
  FILE_LINE,                         // javac, gcc/g++, go, ghc, ruby, node, swipl, java stack traces
  /File "[^"]*", line (\d+)/,        // CPython tracebacks
  /\bon line (\d+)/,                 // PHP
];

/**
 * @param {string} text  stderr of a run
 * @returns {{line:number, column:number|null, text:string, kind:'error'|'warning'|'trace'}[]}
 */
export function parseDiagnostics(text) {
  if (!text) return [];
  // Python uses `File "...", line N` for syntax errors too, not just in tracebacks,
  // so only call it a trace line if there's really a traceback.
  const hasTraceback = /Traceback \(most recent call last\)/.test(text);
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
      // Only one entry per line number. PHP prints every message twice (stdout + stderr)
      // and Node repeats the line in the header and again in the stack trace.
      if (!seen.has(n)) {
        seen.add(n);
        const isTrace = /^\s*at\s/.test(raw) || (hasTraceback && /^\s*File "/.test(raw));
        const kind = /warning/i.test(line) ? "warning" : isTrace ? "trace" : "error";
        out.push({ line: n, column: m[2] ? parseInt(m[2], 10) : null, text: line.trim(), kind });
      }
      break;
    }
  }
  return out;
}
