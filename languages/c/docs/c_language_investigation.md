# C Language Investigation (Task A)

**Course:** WIF3010 — Programming Language Paradigms  
**Group:** Syntax Squad (Group 1) — C Language Module  

## 1. Programming Paradigm and Major Characteristics
- **Paradigm:** Imperative and procedural programming language. Programs are structured around explicit state changes via statements, assignments, control flow (`if`, `while`, `for`, `switch`), and functions.
- **Key Characteristics:**
  - Lightweight, low-level access to memory via pointers and pointer arithmetic.
  - Small core language with a standard library (`libc`) rather than heavy built-in runtime abstractions.
  - Predictable performance and minimal runtime overhead, making it suitable for systems programming, compilers, and execution runtimes.
  - Undefined behavior (UB) exists for certain invalid operations (such as out-of-bounds memory access, signed integer overflow, or uninitialized reads) so compilers can optimize aggressively.

## 2. Compiler Implementation and Compilation Pipeline
- **Compiler:** GCC (GNU Compiler Collection), which translates C source code into native machine code for the target architecture.
- **Compilation Stages:**
  1. **Preprocessing (`cpp`):** Expands `#include` headers, `#define` macros, and conditional directives (`#ifdef`, etc.).
  2. **Compilation:** Parses tokens/AST, performs semantic and type checks, optimizes code, and emits assembly (`.s`).
  3. **Assembling:** Converts assembly into relocatable machine object code (`.o` / `.obj`).
  4. **Linking:** Resolves symbol references across object files and libraries (such as `libc`) to produce an executable binary.

## 3. Source-Code Execution Process in MPLab
- Submitted C source code and optional `stdin` are passed through the shared execution interface to the C module (`languages/c/execute`).
- The module writes the source code, compiles it with `gcc`, and separates compiler diagnostics (`compile_error`) from runtime execution.
- When compilation succeeds, the compiled binary runs inside a restricted/isolated execution environment with `stdin` supplied, capturing `stdout`, `stderr`, exit status/code, and execution time (or reporting `timeout` / `runtime_error` as specified).

## 4. Data Types, Variable Binding, and Scope
- **Data Types:**
  - *Basic/Scalar:* `char`, signed/unsigned integer types (`short`, `int`, `long`, `long long`), floating-point types (`float`, `double`, `long double`), and `_Bool` / `bool` (`<stdbool.h>`).
  - *Derived & Composite:* Pointers, arrays, structures (`struct`), unions (`union`), enumerations (`enum`), and function pointers.
- **Variable Binding & Lifetime:**
  - *Static storage duration:* File-scope (global) variables and `static` local variables exist for the entire program lifetime and are initialized once (zero-initialized by default if unspecified).
  - *Automatic storage duration:* Local non-`static` variables are allocated on entry to a block/function and freed on exit; their initial values are indeterminate unless initialized.
  - *Dynamic storage duration:* Allocated manually on the heap via `malloc`/`calloc`/`realloc` and freed explicitly with `free` (`<stdlib.h>`).
- **Scope:** C uses **lexical (block) scope**. Identifiers declared inside `{ ... }` are visible within that block and inner nested blocks unless shadowed by an inner declaration of the same name.

## 5. Type Checking and Error Handling
- **Type Checking:** C is **statically typed** with **weak/flexible type rules** compared to strongly typed languages:
  - Types are checked at compile time, and mismatches or missing declarations can trigger compiler warnings or errors.
  - Implicit conversions (such as integer promotions and usual arithmetic conversions) happen automatically, and explicit casts (`(type)`) can override types—requiring care to avoid truncation or sign issues.
- **Error Handling:**
  - C has no built-in `try/catch` exception mechanism.
  - *Compile-time errors:* Syntax or semantic errors reported by `gcc` to `stderr` with a non-zero compiler exit code (preventing binary execution).
  - *Runtime errors:* Handled via return codes (e.g., `0` for success, non-zero for failure), `errno` (`<errno.h>`), or abnormal termination/signals (such as segmentation faults or `abort()`).

## 6. Runtime Requirements and Dependencies
- **Build-time:** A C compiler toolchain (`gcc`, standard headers, assembler, and linker).
- **Run-time:** Standard C runtime/library support (such as `glibc` or `musl` on Linux, or UCRT/MinGW runtime on Windows) and the target OS/container environment.
- **Security & Isolation:** Because compiled C binaries execute native machine instructions directly, untrusted code must run inside sandboxed/resource-limited environments (enforcing CPU/wall-clock timeouts, memory caps, and restricted filesystem/network access).
