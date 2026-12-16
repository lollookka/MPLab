// Tests that diagnostics.js picks the right line out of real compiler/interpreter output.
// The fixtures were copied from gcc 16, g++ 16, javac 27, Python 3.14, Node 24, Ruby 4.0 and
// PHP 8.2 (with paths changed to /code/ to match the sandbox).
// No Go, Haskell or Prolog yet, we didn't have those toolchains installed.
//
// Run from the repository root:  node frontend/tests/diagnostics.test.mjs
import { readFileSync } from "node:fs";
import { parseDiagnostics } from "../js/diagnostics.js";

const fixtures = JSON.parse(readFileSync(new URL("./fixtures/error-output.json", import.meta.url), "utf8"));
const find = (lang, kind) => fixtures.find((f) => f.lang === lang && f.kind === kind).text;

// [language, which sample, expected entries as "kind@line"]
const cases = [
  ["c", "syntax", ["error@2"]],
  ["c", "runtime", []], // exit(3): C prints no line number
  ["cpp", "syntax", ["error@2"]],
  ["cpp", "runtime", []], // uncaught exception: no line number either
  ["java", "syntax", ["error@3"]],
  ["java", "runtime", ["trace@4"]],
  ["python", "syntax", ["error@1"]], // must be "error", or the playground won't highlight it
  ["python", "runtime", ["trace@1"]],
  ["javascript", "syntax", ["error@1"]],
  ["javascript", "runtime", ["error@2"]], // header and stack frame are the same line -> one entry
  ["ruby", "syntax", ["error@1"]],
  ["ruby", "runtime", ["error@1"]],
  ["php", "syntax", ["error@3"]], // printed twice by PHP -> one entry
  ["php", "runtime", ["error@2"]],
];

let failed = 0;
for (const [lang, kind, expected] of cases) {
  const got = parseDiagnostics(find(lang, kind)).map((d) => `${d.kind}@${d.line}`);
  const ok = JSON.stringify(got) === JSON.stringify(expected);
  if (!ok) failed++;
  console.log(`${ok ? "PASS" : "FAIL"}  ${lang.padEnd(10)} ${kind.padEnd(7)} expected ${JSON.stringify(expected)} got ${JSON.stringify(got)}`);
}
console.log(`\n${cases.length - failed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
