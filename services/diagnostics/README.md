# MPLab Execution Diagnostics

**Owner:** Group 8 (Crashouts) — Shared Platform Responsibility (`services/diagnostics/`)  
**Canonical Implementation:** PR #4 (`8d00d56`, merged 8 December 2026; partner review by Group 9 `@DMK041218`)  
**Full Specification, Verification Report & Frontend Integration Contract:** **[`DIAGNOSTICS_DESIGN.md`](./DIAGNOSTICS_DESIGN.md)**

---

## Overview

`services/diagnostics/describe-execution.mjs` is a zero-dependency ES module that translates any [API_SPEC.md](../../API_SPEC.md) v1.1 `POST /api/execute` response into a normalised UI diagnostic object—without changing the frozen API schema, Group 2's controller, or any language module.

- Returns `null` when `result.status === "success"` (or for unrecognised statuses), so the editor keeps the normal Output panel active.
- Returns `{ title, message, line, details }` for all five API v1.1 failure statuses, extracting clean messages and 1-based line numbers for PHP parse/fatal errors (`main.php`) and providing graceful fallbacks for all other languages and empty `stderr` responses.

## Quick Usage

```js
import { describeExecution } from "./describe-execution.mjs";

const response = {
  status: "compile_error",
  stdout: "",
  stderr: 'Parse error: syntax error, unexpected token "echo" in main.php on line 3',
  exit_code: null,
  execution_time_ms: null,
};

const diagnostic = describeExecution(response, "php");
// {
//   title: "Compilation or syntax error",
//   message: 'syntax error, unexpected token "echo"',
//   line: 3,
//   details: 'Parse error: syntax error, unexpected token "echo" in main.php on line 3'
// }

describeExecution({ status: "success", stderr: "" }, "php");
// null
```

For failures, render `title` and `message` in the status/result bar, highlight `line` in the editor when non-null, and display `details` as plain text inside an expandable panel.

## API v1.1 Status Summary

| API v1.1 `status` | Return Value | `title` | `line` Extraction | Empty-`stderr` Fallback (`message`) |
| :--- | :--- | :--- | :--- | :--- |
| `success` | `null` | — | — | — |
| `compile_error` | Diagnostic object | `"Compilation or syntax error"` | PHP `Parse`/`Fatal` on `main.php` -> `number`; others -> `null` | `"Compilation or syntax error"` |
| `runtime_error` | Diagnostic object | `"Runtime error"` | PHP `Parse`/`Fatal` on `main.php` -> `number`; others -> `null` | `"Runtime error"` |
| `timeout` | Diagnostic object | `"Time limit exceeded"` | `null` | `"Time limit exceeded"` |
| `unsupported_language` | Diagnostic object | `"Unsupported language"` | `null` | `"Unsupported language"` |
| `internal_error` | Diagnostic object | `"Execution unavailable"` | `null` | `"Execution unavailable"` |

## Running Tests

Requires Node.js `>= 18` (uses built-in `node:test` and `node:assert/strict`; no `npm install` needed). From the repository root:

```bash
node --test services/diagnostics/describe-execution.test.mjs
```

## Documentation & Governance

- Read **[`DIAGNOSTICS_DESIGN.md`](./DIAGNOSTICS_DESIGN.md)** for the end-to-end architecture diagram, PHP regex grammar, full 5-test unit and 12-test cross-frontend verification tables, and the 4-point Group 3 frontend wiring contract (`frontend/js/diagnostics.js` & `frontend/js/views/playground.js`).
- Per [API_SPEC.md](../../API_SPEC.md) §5.4: PRs modifying `services/diagnostics/` require approval from **Group 9**; PRs wiring diagnostics into `frontend/` are coordinated with **Group 3 (`@Aqilamani`)** and reviewed by **Group 6**.
