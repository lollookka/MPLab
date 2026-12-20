# Task D: PHP Programming Language Concept Demonstrations

- **Course:** WIF3010 Programming Language Paradigms (Semester 1, 2026/2027, Universiti Malaya)
- **Project:** MPLab — Multi-Language Programming Lab
- **Group:** Group 8 (Crashouts)
- **Primary Owner:** Abdul Aliff Ammar Bin Abdul Khalid (`22002566`, Task D Examples & Verification Lead)
- **Source Directory:** [`languages/php/examples/`](../examples/README.md) (merged in PR #3, commit `d92726d`, 7 December 2026)
- **Live Verification Environment:** `languages/php/runner.py --api` on bundled PHP `8.5.12` CLI (NTS Visual C++ 2022 x64) + Python `3.12.14` (live verified 16 December 2026; also verified on 3 December & 12 December 2026)

---

## 1. Summary of Repository Demonstration Programs

Group 8 maintains **five core course-concept programs** (satisfying Project Brief Task D) plus **two diagnostic error demonstrations** inside [`languages/php/examples/`](../examples/README.md). All seven files were executed live through `python3 languages/php/runner.py --api` with `MPLAB_PHP_BIN` pointing to PHP `8.5.12` CLI on 16 December 2026:

| # | File | Category | Course Concept Demonstrated | `stdin` | API Status | Exit Code | Live Run Time (16 Dec) |
| :-: | --- | --- | --- | --- | --- | :-: | :-: |
| 1 | [`success.php`](../examples/success.php) | Concept 1 | Standard input, trimming, and explicit `(int)` type conversion | `7\n` | `success` | `0` | `62 ms` |
| 2 | [`dynamic_types.php`](../examples/dynamic_types.php) | Concept 2 | Dynamic value-bound typing and runtime type inspection | *(empty)* | `success` | `0` | `47 ms` |
| 3 | [`array_loop.php`](../examples/array_loop.php) | Concept 3 | Associative arrays (ordered maps) and `foreach` iteration | *(empty)* | `success` | `0` | `45 ms` |
| 4 | [`parameters.php`](../examples/parameters.php) | Concept 4 | Scalar type declarations, default arguments, and pass-by-value | *(empty)* | `success` | `0` | `47 ms` |
| 5 | [`static_scope.php`](../examples/static_scope.php) | Concept 5 | Function-local scope with persistent `static` variable lifetime | *(empty)* | `success` | `0` | `62 ms` |
| 6 | [`syntax_error.php`](../examples/syntax_error.php) | Error Demo 1 | Compile-phase syntax validation (`php -l` `ParseError` on line 3) | *(empty)* | `compile_error` | `null` | `null` |
| 7 | [`runtime_error.php`](../examples/runtime_error.php) | Error Demo 2 | Runtime `Throwable` fault (`DivisionByZeroError` on line 3) | *(empty)* | `runtime_error` | `255` | `62 ms` |

> **Platform newline note (`PHP_EOL`):** On Windows local PHP `8.5.12` CLI, the `PHP_EOL` constant expands to `\r\n`, which appears in the verbatim JSON payloads below. Inside the POSIX Linux Docker container (`mplab-php:local`, PHP `8.2.36`), `PHP_EOL` expands to `\n` (verified on 3 December 2026 in Google Cloud Shell for `success.php` -> `"Double of 7 is 14\n"`).

---

## 2. Five Course Concept Examples

### Example 1: Standard Input and Explicit Integer Conversion (`success.php`)

- **Source file:** [`languages/php/examples/success.php`](../examples/success.php)
- **Course concept:** Stream-based standard input (`STDIN`), string handling, explicit type casting (`(int)`), and arithmetic expression evaluation.
- **How it works:** `fgets(STDIN)` reads one line from the pre-opened CLI input stream, `trim()` strips trailing newline characters, and `(int)` performs an explicit conversion from `string` to `int` before interpolating `$number` and concatenating `($number * 2)` with the `.` string operator.

```php
<?php
$number = (int) trim(fgets(STDIN));
echo "Double of $number is " . ($number * 2) . PHP_EOL;
```

- **Input (`stdin`):** `7\n`
- **Observed human-readable output (`stdout`):**
  ```text
  Double of 7 is 14
  ```
- **Exact live verified `runner.py --api` JSON output (PHP 8.5.12, 16 Dec 2026):**
  ```json
  {"status": "success", "stdout": "Double of 7 is 14\r\n", "stderr": "", "exit_code": 0, "execution_time_ms": 62}
  ```

---

### Example 2: Dynamic Typing and Runtime Type Binding (`dynamic_types.php`)

- **Source file:** [`languages/php/examples/dynamic_types.php`](../examples/dynamic_types.php)
- **Course concept:** Dynamic, value-bound typing (Chapter 5/6: Bindings and Data Types).
- **How it works:** PHP binds data types to runtime values (`zval` tags) rather than permanently to variable identifiers. `$value` first holds an integer (`42`) and is later rebound to a string (`"forty-two"`) without any variable redeclaration. PHP 8's `get_debug_type()` inspects and prints the canonical runtime type name at each point (`int`, then `string`).

```php
<?php
$value = 42;
echo get_debug_type($value), PHP_EOL;

$value = "forty-two";
echo get_debug_type($value), PHP_EOL;
```

- **Input (`stdin`):** *(empty)*
- **Observed human-readable output (`stdout`):**
  ```text
  int
  string
  ```
- **Exact live verified `runner.py --api` JSON output (PHP 8.5.12, 16 Dec 2026):**
  ```json
  {"status": "success", "stdout": "int\r\nstring\r\n", "stderr": "", "exit_code": 0, "execution_time_ms": 47}
  ```

---

### Example 3: Associative Arrays and `foreach` Iteration (`array_loop.php`)

- **Source file:** [`languages/php/examples/array_loop.php`](../examples/array_loop.php)
- **Course concept:** Compound data structures (PHP's unified ordered-map `array`) and iterator-based control flow (`foreach`).
- **How it works:** PHP uses a single ordered hash-table type for both indexed sequences and string-keyed maps. `$prices` maps three item names (`"Pen"`, `"Notebook"`, `"Folder"`) to integer values (`2`, `5`, `3`). The `foreach` construct traverses every element in insertion order without manual index arithmetic, accumulating `Total: 10`.

```php
<?php
$prices = ["Pen" => 2, "Notebook" => 5, "Folder" => 3];
$total = 0;

foreach ($prices as $price) {
    $total += $price;
}

echo "Total: $total", PHP_EOL;
```

- **Input (`stdin`):** *(empty)*
- **Observed human-readable output (`stdout`):**
  ```text
  Total: 10
  ```
- **Exact live verified `runner.py --api` JSON output (PHP 8.5.12, 16 Dec 2026):**
  ```json
  {"status": "success", "stdout": "Total: 10\r\n", "stderr": "", "exit_code": 0, "execution_time_ms": 45}
  ```

---

### Example 4: Default Arguments, Type Hints, and Pass-by-Value (`parameters.php`)

- **Source file:** [`languages/php/examples/parameters.php`](../examples/parameters.php)
- **Course concept:** Subprograms, formal vs actual parameters, default parameter values, scalar type hints, and pass-by-value isolation (Chapter 9: Subprograms).
- **How it works:** `addFee(int $price, int $fee = 2): int` declares integer parameter and return type constraints and supplies a default value (`2`) for `$fee`. Calling `addFee($price)` omits `$fee` (using `2`) and passes `$price` **by value**: mutating `$price += $fee` inside `addFee` returns `12`, while the caller's `$price` remains untouched at `10`.

```php
<?php
function addFee(int $price, int $fee = 2): int
{
    $price += $fee;
    return $price;
}

$price = 10;
echo "With fee: ", addFee($price), PHP_EOL;
echo "Original: $price", PHP_EOL;
```

- **Input (`stdin`):** *(empty)*
- **Observed human-readable output (`stdout`):**
  ```text
  With fee: 12
  Original: 10
  ```
- **Exact live verified `runner.py --api` JSON output (PHP 8.5.12, 16 Dec 2026):**
  ```json
  {"status": "success", "stdout": "With fee: 12\r\nOriginal: 10\r\n", "stderr": "", "exit_code": 0, "execution_time_ms": 47}
  ```

---

### Example 5: Static Local Variable Lifetime (`static_scope.php`)

- **Source file:** [`languages/php/examples/static_scope.php`](../examples/static_scope.php)
- **Course concept:** Distinction between **variable scope** (visibility) and **variable lifetime** (storage duration) (Chapter 5: Names, Bindings, and Scopes).
- **How it works:** Declaring `static $ticket = 0;` inside `nextTicket()` keeps `$ticket` scoped strictly inside the function (inaccessible to global code) while giving it static storage duration across the lifetime of the script. The initialiser (`= 0`) runs once on the first invocation; subsequent calls retain the previous value, yielding `Ticket 1` followed by `Ticket 2`.

```php
<?php
function nextTicket(): int
{
    static $ticket = 0;
    return ++$ticket;
}

echo "Ticket ", nextTicket(), PHP_EOL;
echo "Ticket ", nextTicket(), PHP_EOL;
```

- **Input (`stdin`):** *(empty)*
- **Observed human-readable output (`stdout`):**
  ```text
  Ticket 1
  Ticket 2
  ```
- **Exact live verified `runner.py --api` JSON output (PHP 8.5.12, 16 Dec 2026):**
  ```json
  {"status": "success", "stdout": "Ticket 1\r\nTicket 2\r\n", "stderr": "", "exit_code": 0, "execution_time_ms": 62}
  ```

---

## 3. Two Diagnostic Error Demonstrations

These two companion programs verify MPLab's separation between compile-time syntax failures and runtime execution errors, and feed Group 8's shared diagnostics helper ([`services/diagnostics/describe-execution.mjs`](../../../services/diagnostics/describe-execution.mjs)).

### Error Demo 1: Compile-Phase Syntax Error (`syntax_error.php`)

- **Source file:** [`languages/php/examples/syntax_error.php`](../examples/syntax_error.php)
- **Course concept:** Lexical/syntax analysis phase vs execution phase (`ParseError` caught during `php -l` before any statement runs).
- **How it works:** Line 2 omits the terminating semicolon (`;`). When the Zend parser reads the next `echo` token on line 3, grammar validation fails before execution begins. `runner.py` catches the non-zero `php -l` exit, scrubs the temporary directory path down to `main.php`, and returns `status: "compile_error"` with `stdout: ""`, `exit_code: null`, and `execution_time_ms: null`.

```php
<?php
echo "First statement"
echo "Second statement";
```

- **Input (`stdin`):** *(empty)*
- **Exact live verified `runner.py --api` JSON output (PHP 8.5.12, 16 Dec 2026):**
  ```json
  {"status": "compile_error", "stdout": "", "stderr": "Parse error: syntax error, unexpected token \"echo\", expecting \",\" or \";\" in main.php on line 3\n", "exit_code": null, "execution_time_ms": null}
  ```

---

### Error Demo 2: Runtime `DivisionByZeroError` (`runtime_error.php`)

- **Source file:** [`languages/php/examples/runtime_error.php`](../examples/runtime_error.php)
- **Course concept:** Runtime exception / `Throwable` error propagation in PHP 8 (`ArithmeticError` -> `DivisionByZeroError`).
- **How it works:** The script is syntactically valid, so `php -l` succeeds and Phase 2 (`php -f`) begins executing Zend opcodes. Dividing `$numerator` (`10`) by `0` on line 3 throws an uncaught `DivisionByZeroError`, printing a formatted stack trace to `stderr` and terminating PHP CLI with exit code `255`. `runner.py` maps this to `status: "runtime_error"` with `exit_code: 255` and the measured `execution_time_ms`.

```php
<?php
$numerator = 10;
echo $numerator / 0;
```

- **Input (`stdin`):** *(empty)*
- **Exact live verified `runner.py --api` JSON output (PHP 8.5.12, 16 Dec 2026):**
  ```json
  {"status": "runtime_error", "stdout": "", "stderr": "Fatal error: Uncaught DivisionByZeroError: Division by zero in main.php:3\nStack trace:\n#0 {main}\n  thrown in main.php on line 3\n", "exit_code": 255, "execution_time_ms": 62}
  ```

---

## 4. Supplementary Local Starter Examples (Q&A Archive)

Earlier in Week 2 (18 November 2026), Group 8 also verified five starter CLI concept scripts locally on PHP `8.5.12` covering `01-data-types.php` (`integer` / `string`), `02-function-scope.php` (`inside` / `outside`), `03-parameter-passing.php` (pass-by-value vs pass-by-reference `&`), `04-strict-types.php` (`declare(strict_types=1);` catching `TypeError`), and `05-recursion.php` (recursive summation -> `10`). The five canonical repository examples in Section 2 supersede them for MPLab API submission, while the extra strict-types and pass-by-reference patterns remain tested in Group 8's automated QA suite (`TC-10`) and available for final demonstration Q&A.

---

## 5. Live MPLab Web UI Verification Status (Pending Deployment)

> **Status: PENDING FSKTM VM / Group 3 Live Deployment.**
> All seven programs above have been live-verified locally via `languages/php/runner.py --api` (PHP `8.5.12`), and `success.php`, `syntax_error.php`, and `runtime_error.php` have also been verified end-to-end through Docker (`mplab-php:local`, PHP `8.2.36`) and Group 2's Rust controller (`4efd4ae`) in Google Cloud Shell on 3 December 2026.
>
> **Browser UI execution and screenshot capture** of all five Task D concept programs and two error demos through Group 3's merged web editor (`frontend/`) on the deployed FSKTM Faculty VM remain **pending FSKTM VM access** (coordinated by Group 10 / Faculty IT) and are assigned to **Abdul Aliff Ammar (`22002566`)**. No browser UI screenshots have been fabricated.
