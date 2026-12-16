# Task E: PHP Module Verification and Quality Assurance Test Report

- **Course:** WIF3010 Programming Language Paradigms (Semester 1, 2026/2027, Universiti Malaya)
- **Project:** MPLab — Multi-Language Programming Lab
- **Group:** Group 8 (Crashouts)
- **Primary Owners:** Norfhazleyn Maryam Binti Syamsuddin (`22002638`, Testing & Documentation Lead) & Niu Bingkun (`22090512`, Group Leader & Diagnostics Lead)
- **Verified Repository Deliverables:**
  - PR #3 (`languages/php/`): head commit `f0345ac`, merged into `main` on 7 December 2026 as `d92726d`
  - PR #4 (`services/diagnostics/`): head commit `cb81a98`, merged into `main` on 8 December 2026 as `8d00d56`
- **API Standard:** [MPLab Execution API Specification v1.1](../../../API_SPEC.md) (30 November 2026)

---

## 1. Consolidated Verification Summary

| Verification Layer | Environment & Versions | Scope | Outcome | Evidence Date / Reference |
| --- | --- | --- | --- | --- |
| **1. Unit Tests (`test_runner.py`)** | Local Windows x64, PHP `8.5.12` CLI, Python `3.12.14` | 10 `unittest` cases (5 internal + 5 `--api`) | **10 / 10 PASS** (`7.149 s`, exit `0`) | Live verified 16 Dec 2026 (also `6.901 s` on 12 Dec 2026) |
| **2. Docker + G2 Controller Integration** | Google Cloud Shell Linux Docker, `mplab-php:local` (PHP `8.2.36`), G2 Rust controller (`4efd4ae`) | `GET /api/languages` + 4 `POST /api/execute` cases | **PASS** (`GET` + **4 / 4** `POST`) | Verified 3 Dec 2026 (`MPLab-cloud-test.TDmZNj.log`) |
| **3. Automated PHP + Diagnostics QA Suite** | Local Windows x64, PHP `8.5.12` CLI, Python `3.12.14` (+ Node.js `describe-execution.mjs` in 12 Dec archive) | 15 end-to-end cases (`TC-01..TC-15`) | **15 / 15 PASS** (`9,077 ms` with Node.js on 12 Dec; `7,812 ms` PHP-only rerun 16 Dec) | External Group 8 QA pack (`qa_runner_verification_2026-12-12.json`) & live rerun 16 Dec 2026 |
| **4. Shared Diagnostics Unit & Edge Suites** | Node.js `node:test` (`services/diagnostics/describe-execution.test.mjs` & external `g8_diagnostics_edge_tests.mjs`) | 5 unit + 12 cross-frontend edge cases | **5 / 5 PASS** & **12 / 12 PASS** | See [`services/diagnostics/README.md`](../../../services/diagnostics/README.md) & Group 8's companion `DIAGNOSTICS_DESIGN.md` PR |
| **5. FSKTM VM Sandbox & G7 Cross-Testing** | FSKTM Faculty Linux VM (coordinated by Group 10 / Faculty IT) | `TC-00` live VM controller, `TC-16` OOM, `TC-17` network block, `TC-18` ROFS + 4x concurrency + cleanup, Group 7 sign-off | **PENDING VM ACCESS** | Explicitly not executed yet; zero VM runs fabricated |

---

## 2. Live Unit Test Suite (`languages/php/test_runner.py` — 10/10 PASS)

[`languages/php/test_runner.py`](../test_runner.py) validates both the legacy internal runner schema (`phase`, `stdout`, `stderr`, `exit_code`, `timed_out`, `duration_ms`) and the public API v1.1 `--api` schema (`status`, `stdout`, `stderr`, `exit_code`, `execution_time_ms`), while strictly asserting empty module `stderr` on every invocation.

**Command executed (16 December 2026, with `MPLAB_PHP_BIN` set to bundled PHP `8.5.12` CLI and Python `3.12.14`):**

```powershell
$env:MPLAB_PHP_BIN = "<path-to-php-8.5.12>\php.exe"
python languages/php/test_runner.py -v
```

**Observed verdict:** `Ran 10 tests in 7.149s — OK` (exit code `0`).

| # | Test Method | Mode | Fault / Input Verified | Verified Assertions | Result |
| :-: | --- | --- | --- | --- | :-: |
| 1 | `test_success_reads_student_input` | Internal | `stdin: "7\n"` doubled via `fgets(STDIN)` | `phase="run"`, `exit_code=0`, `timed_out=False`, `stdout="Double of 7 is 14"`, `duration_ms >= 0` | PASS |
| 2 | `test_syntax_error_is_marked_compile` | Internal | Missing `;` on line 2 before `echo` on line 3 | `phase="compile"`, `stdout=""`, `stderr` matches `unexpected token` & `main.php...line 3`, `exit_code=None`, `duration_ms=None` | PASS |
| 3 | `test_runtime_error_retains_exit_code_and_output` | Internal | `echo "start"; echo 10 / 0;` | `phase="run"`, `exit_code != 0`, `stdout="start"`, `Division by zero` in `stderr` | PASS |
| 4 | `test_timeout_uses_requested_limit` | Internal | `usleep(5000000)` with `time_limit_ms=200` | `timed_out=True`, `phase="run"`, `exit_code=None`, `duration_ms=200` | PASS |
| 5 | `test_output_is_truncated_without_losing_error` | Internal | `str_repeat("x", 100000)` + `10 / 0` | `exit_code != 0`, `Division by zero` preserved in `stderr`, exact UTF-8 byte sum `65,536` (`64 KiB`) | PASS |
| 6 | `test_api_success_reads_student_input` | `--api` | `stdin: "7\n"` doubled | `status="success"`, `stdout="14"`, `stderr=""`, `exit_code=0`, `execution_time_ms >= 0` | PASS |
| 7 | `test_api_lint_rejection_uses_compile_error` | `--api` | Missing `;` on line 2 | `status="compile_error"`, `stdout=""`, `main.php...line 3` in `stderr`, `exit_code=None`, `execution_time_ms=None` | PASS |
| 8 | `test_api_runtime_error_preserves_output_and_exit_code` | `--api` | `echo "start"; echo 10 / 0;` | `status="runtime_error"`, `stdout="start"`, `Division by zero` in `stderr`, `exit_code=255` | PASS |
| 9 | `test_api_timeout_uses_shared_limit` | `--api` | `usleep(8000000)` (ignores non-API `time_limit_ms=200`) | `status="timeout"`, `exit_code=None`, `execution_time_ms=5000` (shared API v1.1 limit) | PASS |
| 10 | `test_api_rejects_other_languages` | `--api` | `language="ruby"` | `status="unsupported_language"`, `exit_code=None`, `execution_time_ms=None` | PASS |

---

## 3. Google Cloud Shell Docker & Group 2 Controller Integration (3 December 2026 — PASS)

Ahead of faculty VM provisioning, Niu Bingkun executed a full Linux Docker + HTTP controller integration test in Google Cloud Shell on **3 December 2026**, pairing:

- **PHP Module (Group 8 PR #3):** commit `f0345ac` (`f0345ac8bdd16450ff8f3439a6d7c8666f030034`, later merged unchanged as `d92726d`), Docker image `mplab-php:local` built from `languages/php/Dockerfile` containing Debian Bookworm **PHP `8.2.36` CLI**.
- **Execution Controller (Group 2 PR #2):** Rust Axum controller built with `cargo build --release --locked` at commit `4efd4ae` (`4efd4aedef128284173fba1921fb450ff6ea874f`).
- **Verification Harness:** `run_php_controller_check.sh` -> `check_php_controller.py` (archived in Group 8's external Microsoft Teams / QA pack, outside `lollookka/MPLab`) driving live HTTP requests against the controller on loopback (`127.0.0.1`).

| Check | Endpoint | Payload / Fixture | Observed Result | Verdict |
| --- | --- | --- | --- | :-: |
| Language discovery | `GET /api/languages` | — | HTTP `200`; lists `{"value": "php", "name": "PHP", "available": true}` | **PASS** |
| Case 1: Normal I/O | `POST /api/execute` | [`success.php`](../examples/success.php), `stdin: "7\n"` | `status: "success"`, `stdout: "Double of 7 is 14\n"`, `stderr: ""`, `exit_code: 0` | **PASS** |
| Case 2: Syntax rejection | `POST /api/execute` | [`syntax_error.php`](../examples/syntax_error.php) | `status: "compile_error"`, `stdout: ""`, `main.php` line 3 in `stderr`, `exit_code: null`, `execution_time_ms: null` | **PASS** |
| Case 3: Runtime crash | `POST /api/execute` | [`runtime_error.php`](../examples/runtime_error.php) | `status: "runtime_error"`, `stdout: ""`, `DivisionByZeroError` on `main.php:3`, `exit_code: 255` | **PASS** |
| Case 4: 5-second timeout | `POST /api/execute` | `<?php sleep(10);` | `status: "timeout"`, `exit_code: null`, `execution_time_ms: 5000` | **PASS** |

- **Terminal summary:** `MPLab PHP Docker integration: PASS`
- **Archived test log filename:** `MPLab-cloud-test.TDmZNj.log`

---

## 4. Automated 15-Case PHP + Diagnostics QA Suite (`TC-01..TC-15` — 15/15 PASS)

To validate strict API v1.1 conformance alongside Group 8's shared diagnostics helper ([`services/diagnostics/describe-execution.mjs`](../../../services/diagnostics/describe-execution.mjs)), Group 8 executed its external 15-case automated suite (`g8_php_diagnostics_qa_suite.py --repo <mplab-root> --mode runner`, stored in Group 8's Microsoft Teams / QA pack rather than inside `lollookka/MPLab`) against live `main` (`languages/php/runner.py --api` + Node.js `describeExecution()`).

- **Archived QA snapshot (`qa_runner_verification_2026-12-12.json` in Group 8's external QA pack, 12 December 2026):** **15 / 15 passed**, `0` failed, total elapsed **`9,077 ms`** (verified both PHP runner API v1.1 output and Node.js `describeExecution()` on every case).
- **Live re-verification (16 December 2026, PHP `8.5.12` CLI, Python `3.12.14`):** **15 / 15 passed**, `0` failed, total elapsed **`7,812 ms`** (`node` was not on `PATH` on this workstation, so the 16 December rerun verified all 15 PHP runner API v1.1 contracts directly while skipping the optional Node.js subprocess hook; all `describeExecution()` results in the table below are taken verbatim from `qa_runner_verification_2026-12-12.json`).

Every case asserts: (1) exact 5-field API v1.1 schema, (2) combined UTF-8 byte budget `<= 65,536` bytes, (3) zero temporary directory path leakage (`mplab-php-*/main.php` stripped to `main.php`), and (4) when Node.js is available (as in `qa_runner_verification_2026-12-12.json`), expected `describeExecution(result, language)` output.

| Case ID | Scenario | API `status` | `exit_code` | `execution_time_ms` (12 Dec JSON) | `describeExecution()` Verification | Result |
| :-: | --- | --- | :-: | :-: | --- | :-: |
| **TC-01** | Task D: `success.php` with `stdin: "7\n"` | `success` | `0` | `46 ms` | `null` | **PASS** |
| **TC-02** | Task D: `dynamic_types.php` | `success` | `0` | `46 ms` | `null` | **PASS** |
| **TC-03** | Task D: `array_loop.php` | `success` | `0` | `62 ms` | `null` | **PASS** |
| **TC-04** | Task D: `parameters.php` | `success` | `0` | `46 ms` | `null` | **PASS** |
| **TC-05** | Task D: `static_scope.php` | `success` | `0` | `47 ms` | `null` | **PASS** |
| **TC-06** | UTF-8 multibyte I/O (`"UM — Kuala Lumpur"`) | `success` | `0` | `46 ms` | `null` | **PASS** |
| **TC-07** | Syntax error (`syntax_error.php`, missing `;`) | `compile_error` | `null` | `null` | `title: "Compilation or syntax error"`, `line: 3`, clean message | **PASS** |
| **TC-08** | Runtime `DivisionByZeroError` (`runtime_error.php`) | `runtime_error` | `255` | `46 ms` | `title: "Runtime error"`, `line: 3`, full `#0 {main}` trace | **PASS** |
| **TC-09** | Partial `stdout` (`"before\n"`) preserved before crash | `runtime_error` | `255` | `62 ms` | `title: "Runtime error"`, `line: 1` | **PASS** |
| **TC-10** | `declare(strict_types=1);` `TypeError` | `runtime_error` | `255` | `62 ms` | `title: "Runtime error"`, `line: 2` (callee line; call site line 3 kept in `message` & `#0 main.php(3)`) | **PASS** |
| **TC-11** | Custom non-zero exit code (`exit(7)` + `STDERR`) | `runtime_error` | `7` | `62 ms` | `title: "Runtime error"`, `message: "custom fail"`, `line: null` | **PASS** |
| **TC-12** | 5-second execution timeout (`sleep(10)`) | `timeout` | `null` | `5000 ms` | `title: "Time limit exceeded"`, `message: "Time limit exceeded"`, `line: null` | **PASS** |
| **TC-13** | 64 KiB `stdout`-only truncation (`100,000` `'A'`s) | `success` | `0` | `46 ms` | `null`; exact `65,536` bytes | **PASS** |
| **TC-14** | 64 KiB `stdout` flood + crash (`stderr`-first reserve) | `runtime_error` | `255` | `62 ms` | `title: "Runtime error"`, `line: 1`; `DivisionByZeroError` preserved intact inside exact `65,536` bytes | **PASS** |
| **TC-15** | Unsupported language uppercase guard (`"PHP"`) | `unsupported_language` | `null` | `null` | `title: "Unsupported language"`, `message: "This module only supports PHP."`, `line: null` | **PASS** |

---

## 5. Pending FSKTM Faculty VM Checks (`TC-16..TC-18`) and Group 7 Cross-Group QA Sign-Off

> **Status: PENDING — NOT YET EXECUTED ON FSKTM FACULTY VM.**
> Faculty VM server credentials and deployment scheduling are coordinated by **Group 10** and **FSKTM IT**. The sandbox-boundary tests (`TC-16..TC-18`), live VM controller discovery (`TC-00` and Group 2's [`controller/tests/integration_check.py`](../../../controller/tests/integration_check.py) merged in PR #11 `2680fd4`), and Group 7's formal cross-group QA sign-off remain **pending** until the VM opens.

### 5.1 Pending Faculty VM Verification Matrix

| Case ID | Target Boundary | Test Payload / Command | Expected Result | Assigned Owners | Status |
| :-: | --- | --- | --- | --- | :-: |
| **TC-00** | Live VM language registry & controller integration | `GET /api/languages` + `python3 controller/tests/integration_check.py --url http://127.0.0.1:8000 --lang php` | `php` listed `available: true`; all controller PHP cases (`success`, `stdin`, `compile_error`, `runtime_error`, `output_cap`, `timeout`) PASS | Aqmal Iman (`22002569`), Group 7 | **Pending VM access** |
| **TC-16** | 256 MB memory cap / OOM (`--memory=256m --memory-swap=256m` + `-d memory_limit=256M`) | `<?php $s = str_repeat("A", 300 * 1024 * 1024); echo strlen($s);` | `status: "runtime_error"` (`Allowed memory size of 268435456 bytes exhausted` or SIGKILL exit `137`), container auto-removed (`--rm`), VM unaffected | Khaira Nafisa (`S2197634`), Group 7 | **Pending VM access** |
| **TC-17** | Outbound network isolation (`--network none`) | `<?php $fp = @fsockopen("1.1.1.1", 80, $e, $s, 2); echo $fp ? "LEAK" : "BLOCKED:$e";` | `status: "success"`, `stdout` starts with `BLOCKED:` (never `LEAK`) | Khaira Nafisa (`S2197634`), Group 7 | **Pending VM access** |
| **TC-18** | Read-only root FS + `/tmp` `noexec` + 4x parallel jobs + container cleanup | Attempt write to `/app/hack.txt` (`false`), run `integration_check.py --url http://127.0.0.1:8000 --lang php --concurrency 4`, then `docker ps -aq --filter "name=^mplab-php-"` | Root FS write rejected; all 4 parallel requests return HTTP `200` `success`; `docker ps -aq --filter "name=^mplab-php-"` prints empty output (zero stray containers) | Khaira Nafisa (`S2197634`), Aqmal Iman (`22002569`), Group 7 | **Pending VM access** |

### 5.2 Group 7 Cross-Group QA Sign-Off Status

- **Partner QA Team:** Group 7 (**Team Y**) — Leader: Ye Qinglan (`23105672`, `@ymmm803`); API Integration & Testing: Muhamad Firman Hakim (`23002836`, `@Firman-Hakim`); QA & Demonstration: Wang Zhe (`23097581`).
- **Group 8 QA Lead:** Norfhazleyn Maryam Binti Syamsuddin (`22002638`).
- **Alignment:** Covers every category in Group 7's Minitest baseline (`tests/ruby_executor_test.rb`, currently on Group 7's open PR #1 `group7/ruby-executor`, while `main` currently holds `tests/README.md`: success, syntax error, runtime error, stdin, unsupported language, 5-second timeout + cleanup, and 64 KB output cap) plus Group 8's extended diagnostics, UTF-8, `strict_types=1`, custom exit code, and sandbox boundary cases (`TC-00..TC-18`).

```text
[PENDING — Group 7 Cross-Testing Sign-Off on FSKTM Faculty VM]
Date Executed:          [Pending VM Access]
VM Commit SHA:          [Pending VM Access]
PHP Docker Image:       mplab-php:local ([php -v inside VM container])
Tester (Group 7):       [Ye Qinglan / Muhamad Firman Hakim / Wang Zhe]
Group 8 Witness:        Norfhazleyn Maryam (22002638) / Aqmal Iman (22002569)
QA Suite (--mode http): [Pending: X / 16 PASS (TC-00..TC-15)]
Controller Check:       [Pending: integration_check.py --lang php]
Sandbox Boundary:       [Pending: TC-16 OOM / TC-17 Net / TC-18 ROFS & Cleanup]
GitHub Issues Logged:   [Pending]
```
