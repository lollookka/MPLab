# MPLab Execution Diagnostics — Standalone Design, Verification & Integration Specification

**Module Path:** `services/diagnostics/`  
**Owner:** Group 8 (Crashouts) — Shared Platform Responsibility: *Error Reporting and Execution Diagnostics*  
**Diagnostics & Integration Lead:** Niu Bingkun (`22090512`, GitHub `@Resova137`)  
**Canonical Implementation:** PR #4 (`group8/execution-diagnostics`), authored at `cb81a98` (24 November 2026), approved and merged into `main` on **8 December 2026** at commit `8d00d56` (`8d00d56cebed2892228d6148029d93d47602d30f`) by Group 9 partner reviewer Mingkang (`@DMK041218`)  
**Contract Alignment:** Strictly adheres to [API_SPEC.md](../../API_SPEC.md) **v1.1** (30 November 2026; Sections 1–4 frozen). Where this document and `API_SPEC.md` ever disagree, `API_SPEC.md` takes precedence.

---

## 1. Module Scope, Ownership & Non-Breaking Design Principle

### 1.1 Purpose & Context

In MPLab, every language execution module returns raw toolchain output inside a uniform JSON envelope (`POST /api/execute`). Without a shared diagnostics layer, raw compiler and interpreter messages vary widely across toolchains, empty `stderr` responses (such as a 5-second execution timeout) leave UI error panels blank, and editor widgets must duplicate ad-hoc status-to-message logic.

`services/diagnostics/` provides Group 8's standalone shared-platform diagnostic layer. This document serves as the dedicated specification, architecture reference, verification record, and frontend integration contract for `services/diagnostics/`, complementing (without duplicating or modifying) Group 1's [API_SPEC.md](../../API_SPEC.md).

### 1.2 Ownership & Repository Footprint

Per [API_SPEC.md](../../API_SPEC.md) §5.1, §5.4 and [services/README.md](../README.md), Group 8 owns `services/diagnostics/` (alongside its language module in `languages/php/`). PR #4 (`8d00d56`) established the canonical 3-file implementation (75 lines total):

| File | Origin | Role |
| :--- | :--- | :--- |
| [`describe-execution.mjs`](./describe-execution.mjs) | PR #4 (`8d00d56`, 25 lines) | Zero-dependency ES module exporting `describeExecution(result, language)` |
| [`describe-execution.test.mjs`](./describe-execution.test.mjs) | PR #4 (`8d00d56`, 41 lines) | Unit test suite using Node.js built-in `node:test` and `node:assert/strict` |
| [`README.md`](./README.md) | PR #4 (`8d00d56`, 9 lines; upgraded in docs PR) | Quick-start usage guide, status table, and link to this specification |
| [`DIAGNOSTICS_DESIGN.md`](./DIAGNOSTICS_DESIGN.md) | Standalone docs PR (`group8/diagnostics-docs`) | Standalone design, regex specification, verification report, and G3 integration contract (this document) |

### 1.3 Non-Breaking Design Principle

`services/diagnostics/` is designed around three strict architectural invariants:

1. **Zero schema changes to `API_SPEC.md` v1.1:** It never adds, renames, or removes fields from `POST /api/execute` requests (`{ language, source_code, stdin }`) or responses (`{ status, stdout, stderr, exit_code, execution_time_ms }`), and never alters the six frozen status values in `API_SPEC.md` §3.
2. **Zero coupling to the controller or language modules:** Group 2's Rust execution controller ([`controller/src/lib.rs`](../../controller/src/lib.rs)) continues to return every language module's JSON response unchanged (`API_SPEC.md` §7.3). No language module (`languages/*`) is required to emit diagnostics-specific fields.
3. **Stateless, zero-dependency ES module:** `describeExecution(result, language)` is a pure function with no npm dependencies, no DOM coupling, and no build step—matching Group 3's build-free ES-module frontend ([`frontend/README.md`](../../frontend/README.md)) and running directly under Node.js (`>= 18`) or any modern browser.

---

## 2. End-to-End Architecture & Data Flow

### 2.1 Execution-to-Diagnostic Pipeline

```text
+-------------------------------------------------------------------------+
| Browser Editor — Group 3 (frontend/js/views/playground.js + editor.js)  |
|   User writes code + stdin, clicks Run (or presses Ctrl+Enter)          |
+------------------------------------+------------------------------------+
                                     |
                                     | frontend/js/api.js -> fetch("/api/execute")
                                     | POST /api/execute
                                     | { language, source_code, stdin }
                                     v
+-------------------------------------------------------------------------+
| Reverse Proxy (nginx, /srv/mplab/frontend) -> /api/* -> 127.0.0.1:8000  |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
| Execution Controller — Group 2 (controller/src/lib.rs + main.rs, axum)  |
|   1. Validates JSON body (<= 1 MB) and API v1.1 §4 language allowlist   |
|   2. Acquires semaphore slot (MPLAB_MAX_CONCURRENT; default: host CPU   |
|      count in main.rs, VM systemd: 4; 30 s slot wait -> 503 if busy)    |
|   3. Spawns languages/<language>/execute with JSON on stdin (30 s cap)  |
+------------------------------------+------------------------------------+
                                     |
                                     v
+-------------------------------------------------------------------------+
| Language Sandbox — e.g., Group 8 PHP Module (languages/php/runner.py)   |
|   1. Writes code to temp dir as main.php; runs php -l (10 s cap)        |
|   2. Runs php -f in Docker (--network none, --read-only, 256 MB, 5 s)   |
|   3. Normalises temp path -> "main.php" & caps output at 64 KiB         |
|      (reserving stderr bytes first so stdout floods cannot hide errors) |
+------------------------------------+------------------------------------+
                                     |
                                     | API v1.1 JSON Response (unchanged)
                                     | { status, stdout, stderr,
                                     |   exit_code, execution_time_ms }
                                     v
+-------------------------------------------------------------------------+
| Shared Diagnostics Helper — Group 8 (describeExecution(result, lang))   |
|   - Maps status -> human-readable title (or null for "success")         |
|   - Extracts PHP Parse/Fatal reason + 1-based line (main.php)           |
|   - Falls back cleanly to first stderr line or status title if empty    |
|   - Preserves full trimmed stderr in details                            |
+------------------------------------+------------------------------------+
                                     |
         +---------------------------+---------------------------+
         |                                                       |
         v (status === "success" -> null)                        v (failure -> diagnostic object)
+-----------------------------------------+   +-----------------------------------------------+
| G3 UI — Normal Output Path              |   | G3 UI — Error & Diagnostics Presentation      |
|   - Status badge: "Success"             |   |   - Result bar: badge + diagnostic.message    |
|   - Output tab displays stdout          |   |   - Editor line highlight: diagnostic.line    |
|   - Any non-fatal warnings in stderr    |   |     (paired with parseDiagnostics() markers)  |
|     stay accessible in Errors tab       |   |   - Expandable Errors console: full details   |
+-----------------------------------------+   +-----------------------------------------------+
```

### 2.2 Complementary Boundary With `languages/php/runner.py` and Group 3 `parseDiagnostics()`

- **Upstream invariant ([`languages/php/runner.py`](../../languages/php/runner.py), lines 32, 64–69):** Before returning JSON, Group 8's PHP runner executes PHP with `-n -d display_errors=stderr -d log_errors=0` (line 32), strips host/container temp paths via `.replace(str(source), source.name)` (line 65) so every error references `main.php`, and allocates the 64 KiB output budget to `stderr` before `stdout` (lines 64–69). This guarantees that PHP error headers remain intact and path-normalised even when user code floods `stdout`.
- **Downstream complement (`frontend/js/diagnostics.js`, lines 17–40):** Group 8's `describeExecution(result, language)` produces a **single-object execution summary** (`title`, concise `message`, primary `line`, `details`) covering all six API v1.1 statuses—including empty-`stderr` timeouts and controller errors. Group 3's `parseDiagnostics(text)` scans raw `stderr` lines across all ten toolchains to produce an **array of line markers** (`{ line, column, text, kind }`) for CodeMirror line background highlights (`editor.js` lines 79–80) and clickable `Line N` jump buttons. The two helpers are strictly additive and non-overlapping.

---

## 3. API v1.1 Status-to-Diagnostic Mapping & I/O Contract

### 3.1 Function Signature & Types

```js
import { describeExecution } from "./describe-execution.mjs";

/**
 * @param {{ status: string, stderr: string, stdout?: string,
 *           exit_code?: number | null, execution_time_ms?: number | null }} result
 * @param {string} language  Lowercase API v1.1 §4 language identifier (e.g. "php")
 * @returns {{ title: string, message: string, line: number | null, details: string } | null}
 */
const diagnostic = describeExecution(result, language);
```

- **Success return value:** `null` (signalling that execution succeeded and the UI should not render a failure diagnostic).
- **Failure return object:**
  - `title` (`string`): Normalised human-readable category from the internal `labels` lookup table (`describe-execution.mjs`, lines 1–7).
  - `message` (`string`): Concise single-line error summary suitable for a result bar. Derived in priority order:
    1. Captured PHP error reason (`phpError[1]`) when `language === "php"`, `status` is `compile_error` or `runtime_error`, and the PHP regex matches `firstLine`.
    2. `firstLine` — the first line of `result.stderr.trim()`, split on `/\r?\n/`.
    3. `labels[result.status]` — fallback equal to `title` whenever trimmed `stderr` is empty (`""`).
  - `line` (`number | null`): 1-based source line number (`Number(phpError[2])`) when the PHP regex matches; `null` otherwise.
  - `details` (`string`): Full `result.stderr.trim()` (preserving multi-line stack traces or `""` when `stderr` is empty) for rendering as plain text in an expandable console/details section.

### 3.2 Complete API v1.1 Status-to-Diagnostic Mapping Table

Every status defined in [API_SPEC.md](../../API_SPEC.md) §3 maps deterministically as follows:

| API v1.1 `status` | API v1.1 `exit_code` | API v1.1 `execution_time_ms` | `describeExecution()` Return | `title` | `message` Derivation | `line` | `details` |
| :--- | :---: | :---: | :--- | :--- | :--- | :---: | :--- |
| `success` | `0` | `number` | `null` | — | — (keep Output panel active; warnings in `stderr` stay non-blocking) | — | — |
| `compile_error` | `null` | `null` | Diagnostic object | `"Compilation or syntax error"` | PHP regex group 1 (if `language === "php"` & matched); else `firstLine`; else `"Compilation or syntax error"` | `number` (PHP match) or `null` | `result.stderr.trim()` |
| `runtime_error` | Real non-zero `int` | `number` | Diagnostic object | `"Runtime error"` | PHP regex group 1 (if `language === "php"` & matched); else `firstLine`; else `"Runtime error"` | `number` (PHP match) or `null` | `result.stderr.trim()` |
| `timeout` | `null` | Time limit (`5000`) | Diagnostic object | `"Time limit exceeded"` | `firstLine` if `stderr` non-empty; else `"Time limit exceeded"` | `null` | `result.stderr.trim()` |
| `unsupported_language` | `null` | `null` | Diagnostic object | `"Unsupported language"` | `firstLine` if `stderr` non-empty; else `"Unsupported language"` | `null` | `result.stderr.trim()` |
| `internal_error` | `null` | `null` | Diagnostic object | `"Execution unavailable"` | `firstLine` if `stderr` non-empty; else `"Execution unavailable"` | `null` | `result.stderr.trim()` |

### 3.3 Edge-Case Handling

| Edge Case | Observed Behaviour in `describe-execution.mjs` | Engineering Rationale |
| :--- | :--- | :--- |
| **Unknown, missing, or prototype-key `status`** (e.g., `undefined`, `"network_error"`, `"invalid_request"`, `"toString"`, `"constructor"`) | Line 10 checks `!Object.hasOwn(labels, result.status)` and returns `null`. | Uses ES2022 `Object.hasOwn` instead of `in` or bracket truthiness so `Object.prototype` keys never falsely match and client-only statuses (`invalid_request`, `network_error`) pass through safely to client messages. |
| **Empty or whitespace-only `stderr`** (e.g., `timeout` with `stderr: ""` or `stderr: "  \n"`) | `details` becomes `""`, `firstLine` becomes `""`, `message` falls back via `firstLine \|\| labels[result.status]` to `title` (e.g. `"Time limit exceeded"`), `line` is `null`. | Prevents blank result bars or misleading `"(no errors)"` displays when a sandbox terminates a process without writing to `stderr`. |
| **Multi-line `stderr` (LF `\n` or CRLF `\r\n`)** | `details` retains the complete trimmed text; `firstLine` splits with `details.split(/\r?\n/, 1)[0]`. | Keeps the top status bar single-line across both Linux and Windows line endings while preserving full stack traces in `details`. |
| **Non-fatal PHP warnings on `status: "success"`** | Returns `null` because `"success"` is absent from `labels`. | Matches `API_SPEC.md` §3 (`exit_code: 0` is a successful run); warnings remain readable in `stderr` and can still be styled as `kind: "warning"` by `parseDiagnostics()`. |
| **Non-lowercase `language` (e.g. `"PHP"`)** | `language === "php"` evaluates `false`; regex is skipped and `line` is `null` (and API v1.1 returns `unsupported_language`). | Enforces `API_SPEC.md` §4 case-sensitivity. |
| **Malformed client error objects omitting `stderr` or `result`** | Canonical `describe-execution.mjs` expects a valid API v1.1 response object (`stderr` string). The frontend wrapper in Section 6 adds defensive `!result` and `String(result.stderr \|\| "")` guards. | Keeps the canonical helper minimal and strict to `API_SPEC.md` §2 while hardening browser-side callers against non-API client error objects. |

---

## 4. PHP Parse/Fatal Error Regex & Line Extraction Specification

### 4.1 Canonical Regular Expression

Lines 14–17 of [`services/diagnostics/describe-execution.mjs`](./describe-execution.mjs) apply the following exact regular expression:

```js
const phpError = language === "php" &&
  (result.status === "compile_error" || result.status === "runtime_error")
  ? /^(?:PHP )?(?:Parse error|Fatal error): (.*) in main\.php(?: on line |:)(\d+)$/.exec(firstLine)
  : null;
```

### 4.2 Token-by-Token Grammar Breakdown

| Token | Role |
| :--- | :--- |
| Guard: `language === "php" && (result.status === "compile_error" \|\| result.status === "runtime_error")` | Restricts extraction exclusively to PHP syntax/compile and runtime failures; skips `timeout`, `unsupported_language`, `internal_error`, and all non-PHP languages. |
| `^` ... `$` | Anchors the match to the entire `firstLine` of trimmed `stderr`. |
| `(?:PHP )?` | Accepts both bare `Parse error:` / `Fatal error:` and CLI-prefixed `PHP Parse error:` / `PHP Fatal error:` formats across PHP 8.x builds. |
| `(?:Parse error\|Fatal error): ` | Matches PHP lint (`php -l`) parse errors and PHP execution (`php -f`) fatal errors. |
| `(.*)` (**Group 1 -> `message`**) | Captures the clean human-readable error description without the severity prefix or trailing file/line suffix. Greedy matching intentionally anchors the file/line match to the **final** `in main.php...` token on multi-location PHP 8 `TypeError` lines (e.g., `...called in main.php on line 3 and defined in main.php:2` captures callee `line: 2` while retaining `called in main.php on line 3` inside `message`). |
| ` in main\.php` | Matches the normalised virtual filename guaranteed by `languages/php/runner.py` line 65 (`str(source)` -> `"main.php"`). |
| `(?: on line \|:)` | Handles both PHP syntax-error phrasing (`in main.php on line 3`) and PHP 8 fatal-error phrasing (`in main.php:3`). |
| `(\d+)` (**Group 2 -> `line`**) | Captures the 1-based line number, converted to a JavaScript number via `Number(phpError[2])`. |

### 4.3 Verified Behaviour on Group 8 PHP Error Fixtures

Both official error fixtures in `languages/php/examples/` were verified end-to-end through `languages/php/runner.py --api` and `describeExecution()` in Group 8's recorded QA run (`qa_runner_verification_2026-12-12.json`, 12 December 2026):

1. **Syntax Error — [`languages/php/examples/syntax_error.php`](../../languages/php/examples/syntax_error.php)** (missing semicolon at line 2, detected by PHP parser at line 3):
   ```php
   <?php
   echo "First statement"
   echo "Second statement";
   ```
   - **API v1.1 Response (`TC-07`):** `status: "compile_error"`, `exit_code: null`, `execution_time_ms: null`, `stderr`:
     `Parse error: syntax error, unexpected token "echo", expecting "," or ";" in main.php on line 3`
   - **`describeExecution(result, "php")` Output:**
     ```json
     {
       "title": "Compilation or syntax error",
       "message": "syntax error, unexpected token \"echo\", expecting \",\" or \";\"",
       "line": 3,
       "details": "Parse error: syntax error, unexpected token \"echo\", expecting \",\" or \";\" in main.php on line 3"
     }
     ```

2. **Runtime Error — [`languages/php/examples/runtime_error.php`](../../languages/php/examples/runtime_error.php)** (division by zero on line 3):
   ```php
   <?php
   $numerator = 10;
   echo $numerator / 0;
   ```
   - **API v1.1 Response (`TC-08`):** `status: "runtime_error"`, `exit_code: 255`, `execution_time_ms: 46`, `stderr`:
     ```text
     Fatal error: Uncaught DivisionByZeroError: Division by zero in main.php:3
     Stack trace:
     #0 {main}
       thrown in main.php on line 3
     ```
   - **`describeExecution(result, "php")` Output:**
     ```json
     {
       "title": "Runtime error",
       "message": "Uncaught DivisionByZeroError: Division by zero",
       "line": 3,
       "details": "Fatal error: Uncaught DivisionByZeroError: Division by zero in main.php:3\nStack trace:\n#0 {main}\n  thrown in main.php on line 3"
     }
     ```

3. **Non-Matching PHP Failures (Graceful Degradation):**
   - Custom non-zero exit (`fwrite(STDERR, "custom fail\n"); exit(7);`, `TC-11`): `title: "Runtime error"`, `message: "custom fail"`, `line: null`, `details: "custom fail"`.
   - Lint timeout (`runner.py` line 100: `"PHP syntax check timed out."`): `title: "Compilation or syntax error"`, `message: "PHP syntax check timed out."`, `line: null`.

### 4.4 Honest Graceful Fallback for the Other 9 Languages

For the other nine MPLab languages (`c`, `cpp`, `java`, `python`, `javascript`, `go`, `ruby`, `haskell`, `prolog`), `describeExecution(result, language)` deliberately does **not** guess compiler-specific regexes:

- It sets `title` from `labels[result.status]`, `message` to the first line of trimmed `stderr` (or `title` if empty), `line: null`, and `details` to the complete trimmed `stderr`.
- **Rationale:** Each compiler/interpreter emits distinct multi-line structures (e.g., CPython puts the file/line on a middle frame and the exception type on the final line; GCC/G++ and `javac` include column numbers and caret snippets). Leaving `line: null` avoids wrong highlights until each language module's live Faculty VM output is verified.
- **UI coverage today:** In Group 3's frontend, [`frontend/js/diagnostics.js`](../../frontend/js/diagnostics.js) (`parseDiagnostics()`) already provides toolchain-specific line extraction across all ten languages (`FILE_LINE`, CPython `File "...", line N`, and PHP `on line N`), while `describeExecution()` supplies the normalised status title, summary bar message, and empty-`stderr` fallback.

---

## 5. Verification & Test Report

> **Environment Transparency Note:** On the Windows workstation used to author this standalone documentation, **Node.js (`node`) is not installed** (`Get-Command node` / `where.exe node` return no binary), so the `.mjs` test suites were **not** re-executed live during this documentation pass. No fresh Node.js test run is claimed here. All pass records below are cited verbatim from:
> 1. Group 8's PR #4 verification log (commit `cb81a98`, 24 November 2026; merged `8d00d56`, 8 December 2026);
> 2. Group 8's recorded 12 December 2026 QA JSON artifact (`qa_runner_verification_2026-12-12.json`, produced by `g8_php_diagnostics_qa_suite.py --mode runner`) and cross-frontend integration test pack (`g8_diagnostics_edge_tests.mjs`); and
> 3. Line-by-line static verification of every assertion against `services/diagnostics/describe-execution.mjs` and `frontend/js/diagnostics.js` on `main`.
>
> Re-run both Node.js suites on any host with Node.js `>= 18` using the commands below to reproduce independently.

### 5.1 Canonical Unit Suite — `services/diagnostics/describe-execution.test.mjs` (5 Tests)

**Command (from repository root):**
```bash
node --test services/diagnostics/describe-execution.test.mjs
```

**Recorded Status:** **5 / 5 PASS** (PR #4 `cb81a98` / merged `8d00d56`; statically verified against current `describe-execution.mjs`; not re-run on this Node-less workstation).

| # | Exact Test Name (`describe-execution.test.mjs`) | Input (`status`, `language`, `stderr`) | Expected Output Verified by Assertion | Recorded Status |
| :-: | :--- | :--- | :--- | :---: |
| 1 | `successful runs do not show an error` | `success`, `"php"`, `""` | `null` | PASS (PR #4 record) |
| 2 | `PHP syntax errors show the reported source line` | `compile_error`, `"php"`, `'Parse error: syntax error, unexpected token "echo" in main.php on line 3'` | `title: "Compilation or syntax error"`, `message: 'syntax error, unexpected token "echo"'`, `line: 3`, `details: stderr` | PASS (PR #4 record) |
| 3 | `PHP runtime errors retain the stack trace as details` | `runtime_error`, `"php"`, `"Fatal error: Uncaught DivisionByZeroError: Division by zero in main.php:3\nStack trace:\n#0 {main}"` | `message: "Uncaught DivisionByZeroError: Division by zero"`, `line: 3`, `details: stderr` | PASS (PR #4 record) |
| 4 | `other languages retain their diagnostics as text` | `runtime_error`, `"python"`, `"ZeroDivisionError: division by zero\n<trace>"` | `title: "Runtime error"`, `message: "ZeroDivisionError: division by zero"`, `line: null`, `details: stderr` | PASS (PR #4 record) |
| 5 | `a timeout has a useful message when stderr is empty` | `timeout`, `"php"`, `""` | `title: "Time limit exceeded"`, `message: "Time limit exceeded"`, `line: null`, `details: ""` | PASS (PR #4 record) |

### 5.2 Cross-Frontend Diagnostic Edge Suite — `g8_diagnostics_edge_tests.mjs` (12 Tests)

This cross-module verification suite (maintained in Group 8's Integration & QA Pack for Group 3 / Group 7 coordination) imports **both** Group 8's `services/diagnostics/describe-execution.mjs` and Group 3's `frontend/js/diagnostics.js` (`parseDiagnostics`) against a local checkout of `lollookka/MPLab`.

**Command:**
```bash
MPLAB_REPO=<path-to-mplab-repo> node --test g8_diagnostics_edge_tests.mjs
```

**Recorded Status:** **12 / 12 PASS** (recorded in Group 8's 12 December 2026 integration prep suite; every assertion statically verified against current `main` `describe-execution.mjs` and `frontend/js/diagnostics.js`; not re-run on this Node-less workstation).

| # | Exact Test Name (`g8_diagnostics_edge_tests.mjs`) | Assertions Verified Across `describeExecution()` & `parseDiagnostics()` | Recorded Status |
| :-: | :--- | :--- | :---: |
| 1 | `1. PHP success returns null in describeExecution and empty array in parseDiagnostics` | `describeExecution` -> `null`; `parseDiagnostics("")` -> `[]` | PASS (12 Dec record) |
| 2 | `2. PHP Parse error without 'PHP ' prefix extracts line 3 in both helpers` | `describeExecution` -> `title: "Compilation or syntax error"`, clean message, `line: 3`; `parseDiagnostics` -> 1 item, `line: 3`, `kind: "error"` | PASS (12 Dec record) |
| 3 | `3. PHP Parse error with 'PHP ' CLI prefix extracts line cleanly` | `PHP Parse error: ... in main.php on line 7` -> `line: 7` and clean message in `describeExecution`; `line: 7` in `parseDiagnostics` | PASS (12 Dec record) |
| 4 | `4. PHP Fatal DivisionByZeroError extracts line 3 and preserves stack trace` | `describeExecution` -> `title: "Runtime error"`, `message: "Uncaught DivisionByZeroError: Division by zero"`, `line: 3`, `details` matches `/Stack trace:/`; `parseDiagnostics` contains `{ line: 3, kind: "error" }` | PASS (12 Dec record) |
| 5 | `5. PHP strict_types TypeError reports callee line 2 and keeps call-site line 3 in message/trace` | `describeExecution` -> `line: 2`, `message` matches `/^Uncaught TypeError:.*called in main\.php on line 3/`, `details` matches `/#0 main\.php\(3\)/` | PASS (12 Dec record) |
| 6 | `6. Empty timeout stderr falls back cleanly to 'Time limit exceeded'` | `describeExecution` -> `{ title: "Time limit exceeded", message: "Time limit exceeded", line: null, details: "" }`; `parseDiagnostics("")` -> `[]` (demonstrates why `playground.js` needs `describeExecution`) | PASS (12 Dec record) |
| 7 | `7. Unsupported language status formats cleanly with line: null` | `language: "rust"` -> `title: "Unsupported language"`, `message: stderr`, `line: null` | PASS (12 Dec record) |
| 8 | `8. Internal error status maps to 'Execution unavailable'` | `"MPLab is busy, try again."` -> `title: "Execution unavailable"`, `message: "MPLab is busy, try again."`, `line: null` | PASS (12 Dec record) |
| 9 | `9. Python traceback: describeExecution keeps text, parseDiagnostics extracts line` | `describeExecution` -> `title: "Runtime error"`, `line: null`, full `details`; `parseDiagnostics` -> `line: 4`, `kind: "trace"` | PASS (12 Dec record) |
| 10 | `10. Java javac compile error: both helpers complement each other` | `describeExecution` -> `title: "Compilation or syntax error"`, `message: "Main.java:5: error: ';' expected"`, `line: null`; `parseDiagnostics` -> `line: 5`, `kind: "error"` | PASS (12 Dec record) |
| 11 | `11. C/C++ GCC compile error with line and column` | `describeExecution` -> `title: "Compilation or syntax error"`, `line: null`; `parseDiagnostics` -> `line: 6`, `column: 12` | PASS (12 Dec record) |
| 12 | `12. PHP non-fatal Warning on success still returns null from describeExecution while parseDiagnostics marks warning` | `describeExecution` -> `null`; `parseDiagnostics` -> `line: 2`, `kind: "warning"` | PASS (12 Dec record) |

### 5.3 Recorded End-to-End Runner + Diagnostics QA Run (`qa_runner_verification_2026-12-12.json`)

On **12 December 2026**, `g8_php_diagnostics_qa_suite.py --mode runner` executed **15 live PHP jobs** through `languages/php/runner.py --api` and piped every API v1.1 response directly into `services/diagnostics/describe-execution.mjs` (**15 / 15 PASS**, `0` failures, total runtime `9077 ms`):

| Case IDs | Category | Observed API v1.1 `status` | Observed `describeExecution()` Result | Pass |
| :--- | :--- | :--- | :--- | :---: |
| `TC-01` – `TC-06`, `TC-13` (7 cases) | 5 Task D concept programs, UTF-8 I/O, 64 KiB stdout-only cap | `success` (`exit_code: 0`) | `null` | 7 / 7 PASS |
| `TC-07` | `syntax_error.php` | `compile_error` (`exit_code: null`) | `title: "Compilation or syntax error"`, `line: 3`, clean message (no temp dir leak) | PASS |
| `TC-08` | `runtime_error.php` | `runtime_error` (`exit_code: 255`) | `title: "Runtime error"`, `line: 3`, `DivisionByZeroError` + full stack trace | PASS |
| `TC-09` | Partial stdout before crash | `runtime_error` (`exit_code: 255`) | `title: "Runtime error"`, `line: 1`, `DivisionByZeroError` | PASS |
| `TC-10` | `declare(strict_types=1)` `TypeError` | `runtime_error` (`exit_code: 255`) | `title: "Runtime error"`, `line: 2`, call site line 3 retained in `message` & `#0` trace | PASS |
| `TC-11` | Custom `exit(7)` with stderr | `runtime_error` (`exit_code: 7`) | `title: "Runtime error"`, `message: "custom fail"`, `line: null` | PASS |
| `TC-12` | 5 s run timeout (`sleep(10)`) | `timeout` (`execution_time_ms: 5000`) | `title: "Time limit exceeded"`, `message: "Time limit exceeded"`, `line: null`, `details: ""` | PASS |
| `TC-14` | 64 KiB stdout flood + fatal error | `runtime_error` (`exit_code: 255`) | `title: "Runtime error"`, `line: 1`, `DivisionByZeroError` preserved intact by stderr-first cap | PASS |
| `TC-15` | Uppercase `"PHP"` language guard | `unsupported_language` (`exit_code: null`) | `title: "Unsupported language"`, `message: "This module only supports PHP."`, `line: null` | PASS |

---

## 6. Group 3 Frontend Integration Contract (`frontend/js/diagnostics.js` & `frontend/js/views/playground.js`)

Group 3 (Team Triple T, Leader: Aqil Amani Bin Misni `23001941`, `@Aqilamani`) merged the shared MPLab web frontend in **PR #9** (`4be5b16`, 4 December 2026). [`frontend/README.md`](../../frontend/README.md) (line 80) explicitly permits Group 8 to extend error parsing inside `frontend/js/diagnostics.js`.

Auditing `main` (`frontend/js/diagnostics.js`, `frontend/js/views/playground.js`, and Group 2's [`controller/DEPLOYMENT.md`](../../controller/DEPLOYMENT.md) §4) identified **four concrete integration points** for wiring PR #4 into the shared web editor without modifying `API_SPEC.md` v1.1:

### 6.1 The Four Integration Points

| # | Target File & Line(s) | Current Behaviour on `main` (`4be5b16`) | Required Wiring / Resolution |
| :-: | :--- | :--- | :--- |
| **1** | [`controller/DEPLOYMENT.md`](../../controller/DEPLOYMENT.md) §4 & [`frontend/js/diagnostics.js`](../../frontend/js/diagnostics.js) | Production nginx sets `root /srv/mplab/frontend;` (and Group 3's local server `languages/java/scripts/run-server.ps1` also serves `frontend/` as web root). An upward relative browser ES import (`../../../services/diagnostics/describe-execution.mjs`) returns **HTTP 404**. | **Recommended (Option A — nginx root-safe, zero ops changes):** Export `describeExecution(result, language)` directly from `frontend/js/diagnostics.js` with parity verified against canonical `services/diagnostics/describe-execution.mjs` (adding defensive `!result` and `String(result.stderr \|\| "")` guards for client-synthesised error objects). *(Alternative Option B: add an nginx `alias` for `/services/diagnostics/`, though this does not cover standalone local static servers.)* |
| **2** | [`frontend/js/views/playground.js`](../../frontend/js/views/playground.js) line 191 | `resultMsg.textContent = r.message \|\| "";` stays **blank** for all API v1.1 errors because `POST /api/execute` returns `{ status, stdout, stderr, exit_code, execution_time_ms }` and never sets `r.message`. | Call `const summary = describeExecution(r, lang.id);` in `showResult(r)` and set `resultMsg.textContent = r.message \|\| summary?.message \|\| "";` (preserving local `r.message` for `invalid_request` / `network_error`, while filling concise API v1.1 summaries). Also fall back to `summary?.line` if `parseDiagnostics` returned empty. |
| **3** | [`frontend/js/views/playground.js`](../../frontend/js/views/playground.js) lines 201–205 & 236–237 | On an empty-`stderr` `timeout` (`sleep(10)` -> `stderr: ""`), `!!r.stderr && r.status !== "success"` leaves the `Errors` tab unhighlighted, and `outPre.textContent` evaluates to `""`, rendering **`"(no errors)"`** for a failed run. | Compute `const hasDiag = Boolean(r.stderr \|\| summary);` for the `Errors` tab badge/count (`has-errors`), and in `selectTab("errors")` use `r.stderr \|\| (r.status === "success" ? "" : r.message \|\| summary?.message \|\| "")` so timeouts display `"Time limit exceeded"`. |
| **4** | [`frontend/js/diagnostics.js`](../../frontend/js/diagnostics.js) line 33 | `const kind = /warning/i.test(line) ? "warning" : /^\s*at\s\|^\s*File "/.test(raw) ? "trace" : "error";` classifies PHP stack frames (`#0 main.php(8): ...`) and trailing `thrown in main.php on line 4` lines as primary `kind: "error"` entries instead of `kind: "trace"`. | Extend the trace pattern on line 33 to `/^\s*(?:at\s\|File "\|#\d+\s\|thrown in\s)/.test(raw)` so PHP `#0`/`#1` frames and `thrown in` trailers are classified cleanly as `kind: "trace"`. |

### 6.2 Reference Frontend Patch Shape

```js
// 1. frontend/js/diagnostics.js — trace classifier (line 33) + nginx root-safe export
const kind = /warning/i.test(line)
  ? "warning"
  : /^\s*(?:at\s|File "|#\d+\s|thrown in\s)/.test(raw)
    ? "trace"
    : "error";

const EXECUTION_LABELS = {
  compile_error: "Compilation or syntax error",
  runtime_error: "Runtime error",
  timeout: "Time limit exceeded",
  unsupported_language: "Unsupported language",
  internal_error: "Execution unavailable",
};

export function describeExecution(result, language) {
  if (!result || !Object.hasOwn(EXECUTION_LABELS, result.status)) return null;

  const details = String(result.stderr || "").trim();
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
```

```js
// 2. frontend/js/views/playground.js — showResult(r) & selectTab("errors")
import { parseDiagnostics, describeExecution } from "../diagnostics.js";

// Inside showResult(r):
const summary = describeExecution(r, lang.id);
const [label, tone] = STATUS_LABELS[r.status] || [r.status, "muted"];
badge.className = "badge " + tone;
badge.textContent = label;
resultMsg.textContent = r.message || summary?.message || "";
// ...
const diags = parseDiagnostics(r.stderr || "");
if (!diags.length && summary?.line) {
  diags.push({ line: summary.line, column: null, text: summary.message, kind: "error" });
}
editor.markLines(diags.filter((d) => d.kind !== "trace" || r.status === "runtime_error"));
const hasDiag = Boolean(r.stderr || summary);
tabs.errors.textContent = "Errors" + (hasDiag ? ` (${Math.max(diags.length, 1)})` : "");
tabs.errors.classList.toggle("has-errors", hasDiag && r.status !== "success");

// Inside selectTab("errors"):
const summary = describeExecution(r, lang.id);
outPre.textContent = r.stderr || (r.status === "success" ? "" : r.message || summary?.message || "");
```

### 6.3 Cross-Group PR Governance (`API_SPEC.md` §5.4)

Per [API_SPEC.md](../../API_SPEC.md) §5.3–5.4, no group pushes directly to `main`, and every PR modifying a shared directory requires review by that directory's designated partner group:

| Target Directory | Owning Group | Required Coordination & Partner Reviewer (`API_SPEC.md` §5.4) | Example Branch |
| :--- | :--- | :--- | :--- |
| `services/diagnostics/` | **Group 8 (Crashouts)** | Reviewed and approved by **Group 9** (partner reviewer, e.g. `@DMK041218`) | `group8/execution-diagnostics` (PR #4, merged `8d00d56`), `group8/diagnostics-docs` |
| `frontend/` (`js/diagnostics.js`, `js/views/playground.js`) | **Group 3 (Team Triple T)** | Coordinated with Group 3 Leader **`@Aqilamani`** (per `frontend/README.md`) and formally approved by **Group 6 (HelloBBQ)** as Group 3's designated `frontend/` partner reviewer | `group8/frontend-diagnostics-hookup` |

---

## 7. Known Limitations & Planned Extensions

1. **Single-language regex extraction (`php`) in `describeExecution()`:** Line extraction inside `services/diagnostics/describe-execution.mjs` intentionally targets verified PHP parse and fatal error strings today. Extending `describeExecution()` with per-language extractors for the remaining nine languages is straightforward once live Faculty VM stderr fixtures are verified with Group 7.
2. **Frontend copy parity if Option A is adopted:** If `describeExecution()` is mirrored inside `frontend/js/diagnostics.js` for nginx root safety, any future change to `services/diagnostics/describe-execution.mjs` should be paired with a parity assertion in `g8_diagnostics_edge_tests.mjs` so the two files never drift.
3. **Live VM browser verification:** Visual verification of syntax line-3 highlighting, runtime stack-trace classification, and empty-`stderr` timeout display in the browser remains tied to merging the Group 3/Group 6-reviewed frontend wiring PR on the Faculty VM.
