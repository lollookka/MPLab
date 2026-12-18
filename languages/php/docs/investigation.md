# Task A: PHP Language Investigation

- **Course:** WIF3010 Programming Language Paradigms (Semester 1, 2026/2027, Universiti Malaya)
- **Project:** MPLab — Multi-Language Programming Lab
- **Group:** Group 8 (Crashouts)
- **Assigned Language:** PHP (PHP CLI / Zend Engine)
- **Module Path:** [`languages/php/`](../README.md) (merged in PR #3, commit `d92726d`, 7 December 2026)
- **Shared-Platform Ownership:** Error Reporting and Execution Diagnostics ([`services/diagnostics/`](../../../services/diagnostics/README.md), merged in PR #4, commit `8d00d56`, 8 December 2026)
- **API Alignment:** [MPLab Execution API Specification v1.1](../../../API_SPEC.md) (30 November 2026)

| Member | Matric No. | Role in Group 8 |
| --- | --- | --- |
| Niu Bingkun | `22090512` | Group Leader, Integration Representative & Diagnostics Lead |
| Khaira Nafisa Binti Mohamed Fuad | `S2197634` | PHP Toolchain & Deployment / VM Lead |
| Aqmal Iman Bin Asmadi Yusri | `22002569` | PHP Execution Module Developer |
| Abdul Aliff Ammar Bin Abdul Khalid | `22002566` | Task D Concept Examples & Verification Lead |
| Norfhazleyn Maryam Binti Syamsuddin | `22002638` | Testing & Documentation Lead |

---

## 1. Introduction

This technical investigation establishes the programming-language foundation for Group 8's PHP execution module in MPLab. In accordance with Task A of the WIF3010 Group Project Brief, it examines PHP's programming paradigms and core characteristics, its Zend Engine compile-to-bytecode architecture, the source-code execution lifecycle, data types, variable binding and scoping rules, type checking and the PHP 7/8 `Throwable` error hierarchy, and the runtime requirements and sandbox constraints needed to execute untrusted student submissions safely.

Every language behaviour illustrated in this document was verified against the group's local PHP 8.5.12 CLI runtime and cross-checked against the merged MPLab PHP execution module (`languages/php/runner.py`, `languages/php/Dockerfile`, and `languages/php/execute`).

---

## 2. Programming Paradigms and Major Language Characteristics

### 2.1 Overview of PHP

PHP (*PHP: Hypertext Preprocessor*) originated in 1994 as a server-side web scripting tool and has evolved into a mature, general-purpose, multi-paradigm language suitable for both web backends and standalone command-line (CLI) applications [1], [2]. For MPLab, student scripts execute through the **PHP CLI SAPI** (*Server Application Programming Interface*) rather than a web server such as Apache or PHP-FPM, allowing direct stdin/stdout/stderr processing without HTTP server overhead.

### 2.2 Multi-Paradigm Support

Modern PHP 8.x supports four programming styles within a single runtime [3]:

1. **Imperative / Procedural Programming:** C-inspired control structures (`if`, `switch`, `match`, `for`, `while`, `foreach`), top-level scripts, and reusable named functions. This is the primary style taught in introductory exercises and demonstrated across `languages/php/examples/`.
2. **Object-Oriented Programming (OOP):** Class-based single inheritance, interfaces, traits (for horizontal code reuse), namespaces, visibility modifiers (`public`, `protected`, `private`), readonly properties, and backed enumerations.
3. **Functional Programming Constructs:** First-class functions, lexical closures (`function (...) use (...)`), concise arrow functions (`fn(...) => ...`), and higher-order array operations (`array_map`, `array_filter`, `array_reduce`). PHP is not purely functional because values and objects remain mutable, yet functional transformations are idiomatic.
4. **Metaprogramming and Reflection:** First-class runtime introspection via the `Reflection` API and structured PHP 8 `#[Attribute]` metadata.

Verified OOP and functional examples (tested on PHP 8.5.12 CLI):

```php
<?php
// Object-oriented encapsulation with typed property
class Counter {
    private int $n = 0;
    public function inc(): int {
        return ++$this->n;
    }
}
$c = new Counter();
echo $c->inc(), PHP_EOL; // Output: 1
```

```php
<?php
// Functional transformation with PHP 8 arrow function and array_map
$nums = [1, 2, 3, 4];
$sq = array_map(fn(int $x): int => $x * $x, $nums);
echo implode(", ", $sq), PHP_EOL; // Output: 1, 4, 9, 16
```

### 2.3 Major Language Characteristics

| Characteristic | PHP 8.x Behaviour | Impact on MPLab Execution |
| --- | --- | --- |
| **Syntax tags** | Code executes inside `<?php ...` tags; text outside tags is emitted verbatim. | Student scripts must begin with `<?php`; invalid syntax fails `php -l` before execution. |
| **Sigil variables** | All variables start with `$` (e.g., `$total`); no static declaration keyword is required. | Clear visual distinction between variables, constants, and functions. |
| **Dynamic, value-bound typing** | Types attach to runtime `zval` values rather than variable identifiers; optional parameter/return type hints add runtime guards. | Enables rapid prototyping alongside optional `declare(strict_types=1);` exercises. |
| **Unified ordered-map array** | A single `array` structure serves both 0-indexed lists and key-value associative maps. | Simplifies collection exercises (`array_loop.php`) with built-in copy-on-write semantics. |
| **Automatic memory management** | Reference counting with a cyclic garbage collector reclaims unreachable values; request-scoped cleanup frees all memory on CLI exit. | Deterministic memory reclamation between disposable sandbox runs; bounded by `-d memory_limit=256M` and Docker `--memory=256m`. |
| **Compile-to-opcode VM** | The Zend Engine compiles the whole file into opcodes before executing the first statement. | Allows MPLab to separate syntax validation (`php -l`) from runtime execution (`php -f`). |

### 2.4 Evaluation Criteria and Paradigm Comparison

Evaluated against Sebesta's classical programming-language criteria [1]:

- **Readability:** C-style braces, explicit `$` variable prefixes, and expressive PHP 8 type declarations make short algorithmic and web scripts straightforward to read, though legacy standard-library parameter-order inconsistencies remain a known trade-off.
- **Writability:** Dynamic typing, native string interpolation (`"Total: $total"`), built-in associative arrays, and default arguments reduce boilerplate for classroom problems.
- **Reliability:** Weak scalar coercion by default can mask subtle type bugs unless `declare(strict_types=1);` and explicit type hints are enabled; however, PHP 8's conversion of most fatal engine errors into catchable `Error` objects under `Throwable` significantly improves fault diagnostics [4].
- **Cost:** PHP is open-source, lightweight to install (`php-cli` in Debian Bookworm), fast to start in CLI mode (~45–62 ms per invocation locally), and requires no external build toolchain or linker.

| Language | Primary Implementation | Compilation / Execution Model | Typing Discipline |
| --- | --- | --- | --- |
| **C / C++** | GCC / G++ | Ahead-of-time compilation to native machine code | Static |
| **Java** | OpenJDK (`javac` + JVM) | Explicit bytecode compilation (`.class`) + JVM interpretation/JIT | Static |
| **Python** | CPython | Automatic AST-to-bytecode compilation + Python Virtual Machine | Dynamic, strong |
| **PHP** | PHP CLI (Zend Engine) | Automatic AST-to-opcode compilation + Zend Virtual Machine (optional OPcache/JIT) | Dynamic, weak by default (opt-in `strict_types=1`) |

---

## 3. Compiler / Interpreter Implementation and Zend Engine Execution Pipeline

### 3.1 Hybrid Compile-to-Bytecode Virtual Machine

Although PHP is frequently categorised informally as an "interpreted language," the standard PHP runtime is **not** a pure line-by-line source interpreter. Instead, PHP CLI executes programs on the **Zend Engine** (Zend Engine v4.x in PHP 8.x), a hybrid compile-to-bytecode virtual machine implemented in C [2], [5].

Before executing a single instruction, the Zend Engine parses and compiles the entire source file into an array of intermediate instructions (`zend_op_array`, commonly called **Zend opcodes**). Consequently, a syntax error on the last line of a PHP file prevents the first line from executing.

### 3.2 Six-Stage Source-Code Execution Lifecycle

When PHP CLI runs a script (`main.php`), source code traverses six internal stages:

1. **Source Input (`<?php` Tag Recognition):** The CLI SAPI reads UTF-8 source bytes from `main.php`. Only code inside `<?php` blocks enters the PHP scanner.
2. **Lexical Analysis (Tokenisation):** The Zend lexer (generated with `re2c`) breaks the character stream into typed tokens (`T_OPEN_TAG`, `T_VARIABLE`, `T_LNUMBER`, operators, delimiters). PHP exposes this exact lexer through `token_get_all()`. For example, tokenising `<?php $x = 5 + 7;` on PHP 8.5.12 yields:
   ```text
   T_OPEN_TAG:<?php  T_VARIABLE:$x CHAR:= T_LNUMBER:5 CHAR:+ T_LNUMBER:7 CHAR:;
   ```
3. **Syntax Analysis and AST Generation:** The Bison-generated parser validates token grammar and constructs an Abstract Syntax Tree (AST). Any grammatical violation (such as a missing semicolon) halts execution immediately with a `ParseError` and exit code `255` before any opcode runs.
4. **Opcode Compilation:** The Zend compiler walks the AST and emits low-level Zend opcodes (such as `ASSIGN`, `ADD`, `ECHO`, `DO_FCALL`) along with symbol/constant tables.
5. **Zend Virtual Machine Execution:** The Zend VM executes opcodes sequentially, evaluating expressions, managing activation frames on the call stack, allocating `zval` structures, and propagating uncaught `Throwable` objects.
6. **CLI SAPI Teardown:** Standard output (`stdout`) and standard error (`stderr`) buffers are flushed, memory arenas are released, and the process terminates with exit code `0` (normal completion), a script-supplied code from `exit(k)`, or `255` (uncaught fatal `Error`/`Exception`).

### 3.3 OPcache, JIT, and MPLab's Two-Phase Execution Wrapper

In long-lived web servers (PHP-FPM / Apache), **Zend OPcache** persists compiled opcode arrays in shared memory across requests, and PHP 8's optional **Just-In-Time (JIT)** compiler lowers hot opcode traces to native machine code [5]. In MPLab, however, each student submission runs once inside a fresh, disposable container (`languages/php/execute`) with no shared cross-job state.

To map PHP's execution lifecycle cleanly onto [API_SPEC.md](../../../API_SPEC.md) Section 3, `languages/php/runner.py` explicitly separates the compilation phase from the execution phase:

- **Phase 1 — Syntax Check (`php -n -d display_errors=stderr -d log_errors=0 -d memory_limit=256M -l main.php`):** Runs stages 1–4 only (lexing, parsing, AST, and opcode compilation) under a **10-second** limit (`LINT_TIMEOUT_SECONDS = 10`). Any non-zero exit code returns `status: "compile_error"` with `exit_code: null` and `execution_time_ms: null`.
- **Phase 2 — Execution (`php -n -d display_errors=stderr -d log_errors=0 -d memory_limit=256M -f main.php`):** Runs stages 1–6 with redirected `stdin.txt` under a **5-second** limit (`MAX_RUN_MS = 5_000`), returning `success`, `runtime_error`, or `timeout`.

```mermaid
flowchart TD
    A["Submitted PHP Source (main.php) + stdin"] --> B["MPLab Phase 1: php -n -l (10 s cap)"]
    B --> C["Zend Lexer (Tokens) -> Parser (AST) -> Opcode Check"]
    C -->|"Syntax Error / Lint Timeout"| D["API status: compile_error (exit_code: null, time: null)"]
    C -->|"Exit 0 (Valid Syntax)"| E["MPLab Phase 2: php -n -f (5 s cap, 256 MB cap)"]
    E --> F["Zend Compiler -> Opcode Array (zend_op_array)"]
    F --> G["Zend Virtual Machine Execution"]
    G -->|"Runs > 5 s (SIGKILL process group)"| H["API status: timeout (exit_code: null, time: 5000)"]
    G -->|"Uncaught Error / OOM / Non-zero exit"| I["API status: runtime_error (real exit_code, elapsed ms)"]
    G -->|"Normal Exit 0"| J["API status: success (exit_code: 0, elapsed ms)"]
```

---

## 4. Data Types, Variable Binding, Scope, and Parameter Passing

### 4.1 Built-in Data Type Categories

PHP classifies its built-in runtime types into three main groups plus PHP 8 composite type declarations [3]:

| Category | Types | Examples | Notes |
| --- | --- | --- | --- |
| **Scalar** | `bool`, `int`, `float`, `string` | `true`, `42`, `3.14`, `"PHP"` | Platform-sized signed integer (64-bit on x86_64); binary-safe strings. |
| **Compound** | `array`, `object`, `callable`, `iterable` | `["Pen" => 2]`, `new Counter()` | `array` is an ordered hash map; `object` stores an object handle to heap state. |
| **Special** | `null`, `resource` | `null`, `STDIN` | `STDIN` / `STDOUT` / `STDERR` are pre-opened CLI stream resources. |
| **Composite declarations (PHP 8)** | Nullable (`?int`), Union (`int\|float`), Intersection (`A&B`), `void`, `mixed`, `never` | `function addFee(int $price, int $fee = 2): int` | Checked at runtime upon function entry/return or property write. |

PHP 8's `get_debug_type($value)` returns canonical names (`int`, `string`, class names) rather than the legacy `gettype()` labels (`integer`, `double`), making it ideal for Task D teaching demos (`dynamic_types.php`).

### 4.2 Dynamic Variable Binding and Copy-on-Write Semantics

A **binding** associates a variable name with attributes such as type, memory address, and value [1]. In PHP:

- **Dynamic type binding:** Variable names (`$value`) have no fixed compile-time type. Reassigning `$value = 42;` to `$value = "forty-two";` dynamically rebinds `$value` to a new `zval` carrying a `string` type tag.
- **Binding time:** Variables are created on first assignment at runtime; reading an unassigned variable triggers an `E_WARNING` (*Undefined variable*) and evaluates to `null`.
- **Copy-on-write (CoW) for arrays and scalars:** Assigning `$b = $a` or passing an array by value shares the underlying storage until one side mutates it, at which point Zend transparently clones the array buffer. Objects, by contrast, pass an **object handle** by value: mutating a property on `$obj` inside a function updates the same heap object visible to the caller.

### 4.3 Variable Scope and Lifetime

PHP's scoping rules differ sharply from C, Java, and Python [3]:

| Scope Kind | PHP Rule | Example / Behaviour |
| --- | --- | --- |
| **Function scope (no block scope)** | Variables assigned inside `if`, `for`, or `foreach` blocks remain visible throughout the enclosing function or top-level script. | `if (true) { $inside = "visible"; } echo $inside;` prints `visible` (verified on PHP 8.5.12). |
| **Isolated global scope** | Top-level global variables are **not** implicitly visible inside functions. Functions must explicitly import them with `global $x;` or read `$GLOBALS['x']`. | Prevents accidental shadowing/mutation of global state inside helper functions. |
| **Superglobals** | Built-in arrays such as `$_ENV`, `$_SERVER`, and `$GLOBALS` are accessible in every scope without `global`. | Available automatically in CLI scripts. |
| **Closure lexical capture** | Anonymous functions (`function () use ($x)`) explicitly capture outer variables by value (or `&$x` by reference); arrow functions (`fn($y) => $x + $y`) automatically capture outer variables by value. | Supports functional programming while preserving explicit state boundaries. |
| **`static` local lifetime** | Declaring `static $ticket = 0;` inside a function keeps **scope** strictly local to that function while extending **lifetime** across the entire script execution. | Initialised once on first call; demonstrated in `languages/php/examples/static_scope.php`. |

### 4.4 Parameter Passing

- **Pass-by-value (default):** Modifications to scalar or array parameters inside a function do not mutate the caller's variable (demonstrated in `languages/php/examples/parameters.php`, where `$price += $fee` returns `12` while the caller's `$price` stays `10`).
- **Default arguments:** Optional trailing parameters (e.g., `int $fee = 2`) supply fallback values when omitted by the caller.
- **Explicit pass-by-reference (`&$param`):** Prefixing a parameter with `&` aliases the caller's variable directly so mutations persist after the function returns:
  ```php
  <?php
  function bump(int &$n): void { $n++; }
  $x = 7;
  bump($x);
  echo $x, PHP_EOL; // Verified output on PHP 8.5.12: 8
  ```

---

## 5. Type Checking and the `Throwable` Error Hierarchy

### 5.1 Coercive vs Strict Type Checking

PHP performs type checking dynamically at runtime, offering two modes for typed function parameters and return values [3]:

1. **Coercive (weak) mode (default):** PHP implicitly converts compatible scalar values when possible. For example, arithmetic `"5" + 3` evaluates to `int(8)` (verified on PHP 8.5.12), and passing `"7"` to `function f(int $n)` coerces `"7"` to `7`.
2. **Strict mode (`declare(strict_types=1);`):** Placed as the first statement in a calling file, strict mode disables implicit scalar coercion for function calls originating from that file (except widening `int` to `float`). Passing `"7"` to `doubleInt(int $n)` immediately throws a `TypeError` (verified in QA test `TC-10`):
   ```text
   Fatal error: Uncaught TypeError: doubleInt(): Argument #1 ($n) must be of type int, string given, called in main.php on line 3 and defined in main.php:2
   Stack trace:
   #0 main.php(3): doubleInt('7')
   #1 {main}
     thrown in main.php on line 2
   ```
   Notably, PHP 8 places the callee's definition line (`main.php:2`) on the fatal header and `thrown in` footer while recording the call site (`main.php on line 3` and `#0 main.php(3)`) inside the message and stack trace. Group 8's diagnostics helper (`services/diagnostics/describe-execution.mjs`) preserves both pieces of information so students can locate both the signature and the invalid call.

Explicit casts — `(int)`, `(float)`, `(string)`, `(bool)`, `(array)` — convert values deterministically regardless of strict mode, as shown in `languages/php/examples/success.php` (`$number = (int) trim(fgets(STDIN));`).

### 5.2 PHP 7 / PHP 8 `Throwable` Error Hierarchy

PHP 7 unified internal engine failures and user exceptions under the common `Throwable` interface, and PHP 8 promoted additional runtime faults (such as division by zero and invalid argument values) from warnings into concrete `Error` subclasses [4]:

```mermaid
classDiagram
    class Throwable {
        <<interface>>
        +getMessage() string
        +getCode() int
        +getFile() string
        +getLine() int
        +getTraceAsString() string
    }
    class Error
    class Exception
    class CompileError
    class ParseError
    class TypeError
    class ArithmeticError
    class DivisionByZeroError
    class ValueError
    class LogicException
    class InvalidArgumentException
    class RuntimeException

    Throwable <|.. Error
    Throwable <|.. Exception
    Error <|-- CompileError
    CompileError <|-- ParseError
    Error <|-- TypeError
    Error <|-- ArithmeticError
    ArithmeticError <|-- DivisionByZeroError
    Error <|-- ValueError
    Exception <|-- LogicException
    LogicException <|-- InvalidArgumentException
    Exception <|-- RuntimeException
```

Programs can intercept both `Exception` and `Error` subclasses using `try / catch / finally`:

```php
<?php
try {
    echo intdiv(10, 0);
} catch (DivisionByZeroError $e) {
    echo "Caught: " . $e->getMessage(), PHP_EOL;
}
// Verified output on PHP 8.5.12: Caught: Division by zero
```

### 5.3 Error Categories and MPLab API v1.1 Status Mapping

| Error Category | PHP Runtime Behaviour | Exit Code | MPLab API v1.1 `status` |
| --- | --- | --- | --- |
| **Syntax / Parse error** | Rejected during `php -l` (`ParseError`, e.g., missing `;` reported on the next token line). | `255` from `php -l` -> API `null` | `compile_error` (`execution_time_ms: null`) |
| **Uncaught `Error` / `Exception`** | Aborts during `php -f` (`DivisionByZeroError`, `TypeError`, etc.) with stack trace on `stderr`. | `255` | `runtime_error` (elapsed ms) |
| **Memory exhaustion (OOM)** | Exceeding `MAX_MEMORY_MB = 256` (`-d memory_limit=256M`) emits fatal OOM error (`255`), or container cgroup SIGKILL (`-9`) normalised by `runner.py` L135–L136 via `128 - exit_code` -> `137`. | `255` or `137` | `runtime_error` (elapsed ms) |
| **Custom script failure** | Explicit `exit(k)` with `k != 0`. | `k` (e.g., `7`) | `runtime_error` (elapsed ms) |
| **Non-fatal `E_WARNING` / `E_NOTICE`** | Printed to `stderr` via `-d display_errors=stderr`; script continues and exits `0` unless halted. | `0` | `success` (warnings still captured in `stderr`) |
| **Logical error** | Program executes without runtime error but emits wrong output; caught by automated assessment test cases (Group 5). | `0` | `success` |

---

## 6. Runtime Requirements, Dependencies, and Sandbox Boundaries

### 6.1 Minimal Runtime Footprint

Because MPLab evaluates standalone single-file student scripts, the PHP execution environment requires **only** the PHP CLI binary (`php-cli`) and its built-in standard extensions — no web server (Apache/Nginx), no PHP-FPM daemon, no database server, and no Composer third-party package downloads. Excluding Composer packages also reinforces `--network none` offline sandboxing.

### 6.2 Verified Environments vs Pending Deployment Environment

To avoid conflating distinct test environments, Group 8 tracks each runtime separately:

| Environment | OS / Base Image | PHP Version & Engine | Verification Status |
| --- | --- | --- | --- |
| **Local Developer Machine** | Windows (x64), Python 3.12.14 | PHP `8.5.12` (cli, NTS Visual C++ 2022 x64), Zend Engine `v4.5.12`, 30 compiled PHP modules (`php -m`, including `Core`, `SPL`, `standard`, `json`, `pcre`, `tokenizer`, `Reflection`, `Zend OPcache`) | **Verified** (18 Nov, 3 Dec, 12 Dec, and 16 Dec 2026) |
| **Cloud Shell Docker Sandbox** | `python:3.12-slim-bookworm` + Debian `coreutils` + `php-cli` | PHP `8.2.36` (cli) inside `mplab-php:local` | **Verified** (3 Dec 2026, `MPLab-cloud-test.TDmZNj.log`, 4/4 controller API tests PASS) |
| **FSKTM Faculty VM** | POSIX Linux VM (to be confirmed by Group 10 / Faculty IT) | Debian Bookworm `php-cli` inside `mplab-php:local` | **Pending Group 10 / Faculty IT VM access** |

### 6.3 Deterministic CLI Configuration and API v1.1 Resource Limits

Every invocation in `languages/php/runner.py` passes `-n -d display_errors=stderr -d log_errors=0 -d memory_limit=256M`:

- `-n` ignores any host or container `php.ini` files so execution never drifts across machines.
- `-d display_errors=stderr` and `-d log_errors=0` guarantee that all syntax and runtime diagnostics flow exclusively to `stderr` without polluting `stdout` or attempting writes to read-only log paths.
- `-d memory_limit=256M` aligns PHP's internal allocator with the container's `--memory=256m --memory-swap=256m` cgroup cap.

| Resource / Control | API_SPEC.md v1.1 Limit | Enforced in Group 8 PHP Module |
| --- | --- | --- |
| **Syntax check / compile time** | `10 seconds` | `LINT_TIMEOUT_SECONDS = 10` (`php -l`; returns `lint_error or lint_out` at `runner.py` L102) |
| **Program execution time** | `5 seconds` | `MAX_RUN_MS = 5_000` (`php -f`, `os.killpg(..., SIGKILL)` on POSIX; negative signal exit codes mapped via `128 - exit_code` at `runner.py` L135–L136) |
| **Memory** | `256 MB` | Docker `--memory=256m --memory-swap=256m` + `MAX_MEMORY_MB = 256` (`runner.py` L16, passed as `-d memory_limit=256M`) |
| **Output size & error guard** | `64 KB` | `MAX_OUTPUT_BYTES = 64 * 1024` (`65,536` bytes combined, `stderr` reserved first); `(OSError, ValueError)` caught at `runner.py` L147–L153 returning `internal_error` (exit `0` in `--api` mode, `1` in internal mode) |
| **Network access** | Blocked | Docker `--network none` |
| **CPU, processes & filesystem** | Sandbox-isolated | Docker `--cpus=1 --pids-limit 32 --user 65534:65534 --cap-drop ALL --security-opt no-new-privileges --read-only --tmpfs /tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777` |
| **Overall response deadline** | `30 seconds` (controller) | Container `ENTRYPOINT` `timeout --kill-after=1s 22s` (finishes ahead of controller backstop) |

---

## 7. References

- [1] R. W. Sebesta, *Concepts of Programming Languages*, 12th ed. New York, NY, USA: Pearson, 2019.
- [2] The PHP Group, "PHP Manual: Command Line Usage (CLI SAPI)," 2026. Available: <https://www.php.net/manual/en/features.commandline.php>
- [3] The PHP Group, "PHP Manual: Language Reference — Types, Variables, Variable Scope and Functions," 2026. Available: <https://www.php.net/manual/en/langref.php>
- [4] The PHP Group, "PHP Manual: Errors in PHP 7 and PHP 8 (Throwable Hierarchy)," 2026. Available: <https://www.php.net/manual/en/language.errors.php7.php>
- [5] The PHP Group, "PHP Manual: OPcache and Just-In-Time (JIT) Compilation," 2026. Available: <https://www.php.net/manual/en/book.opcache.php>
- [6] WIF3010 Group 1, *MPLab Execution API Specification (`API_SPEC.md`, Version 1.1)*, 30 November 2026. Available: [`../../../API_SPEC.md`](../../../API_SPEC.md)
- [7] R. J. Raja Yusof, *WIF3010 Group Project Brief: MPLab Collaborative Development of a Multi-Language Online Programming and Assessment Platform*, FSKTM, Universiti Malaya, Semester 1, 2026/2027.
