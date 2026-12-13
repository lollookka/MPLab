# Task A Language investigation

**Group:** 9
**Language:** Haskell
**Member 1:** DONG MINGKANG (22121729)

## Paradigm and major characteristics

Haskell is a general-purpose, purely functional language. Its standard describes non-strict evaluation, higher-order functions, static polymorphic typing, algebraic data types, pattern matching, list comprehensions, modules and monadic input/output [1]. A function can be passed to another function, returned as a result or stored in a data structure. Recursion and functions such as `map` and `foldr` are common ways to process collections.

Pure expressions have no implicit input/output or mutable global state. Effects are represented explicitly, for example by a value of type `IO ()`. The `main` action describes the entry point of an executable. Purity does not mean that programs cannot read input, write files or use mutable references; such operations are expressed through effectful interfaces rather than hidden inside ordinary pure functions.

Haskell has non-strict semantics. GHC commonly implements this using lazy evaluation: expressions may be represented by suspended computations and evaluated when their results are needed. For example, `take 3 [1..]` can produce `[1,2,3]` without constructing an entire infinite list. This is not a promise that every expression remains unevaluated: optimisations and strict operations can force evaluation. An error in a delayed expression can surface later, when a result is printed or otherwise demanded [1], [2].

## Data types

| Type or construct | Meaning | Example |
|---|---|---|
| `Int` | Bounded machine-sized integer | `42 :: Int` |
| `Integer` | Arbitrary-precision integer, limited by available resources | `factorial 30 :: Integer` |
| `Float`, `Double` | Floating-point numbers | `3.5 :: Double` |
| `Bool`, `Char` | Boolean and Unicode character | `True`, `'H'` |
| `[a]` | Homogeneous list | `[1,2,3] :: [Int]` |
| `String` | Type synonym for `[Char]` | `"Haskell"` |
| `(a,b)` | Pair whose elements may have different types | `(9,"Haskell")` |
| `Maybe a`, `Either e a` | Explicit absence or a result with an error alternative | `Just 3`, `Left "invalid input"` |
| `data` declaration | User-defined algebraic data type | `data Result = Pass | Fail` |

Type classes describe supported operations. For example, `(+) :: Num a => a -> a -> a` works for types with a `Num` instance. This is constrained polymorphism, not permission to combine unrelated types [3].

## Binding and scope

Ordinary names are immutable bindings rather than imperative assignment targets. A `let` introduces local declarations, and `where` attaches local declarations to a binding. Function parameters and pattern variables introduce names in their bodies. Haskell uses lexical scope: the declaration structure determines which binding a name refers to, rather than the function call stack. Local names can shadow outer names. Rebinding a name in a later GHCi command changes the interactive environment; it does not make an existing pure value mutable [2], [3].

```haskell
module Main where

base :: Int
base = 10

addBase :: Int -> Int
addBase n = let offset = 2 in n + base + offset

main :: IO ()
main = print (addBase 3)  -- 15; offset is local to addBase
```

## Implementation and execution mechanism

Our selected implementation is the Glasgow Haskell Compiler (GHC), with its interactive environment GHCi. The toolchain demonstration fixes GHC at **9.6.7**, not a moving `latest` release. GHCi is part of GHC rather than a separate language implementation [4], [5].

The normal compiled path is:

```text
Main.hs
  -> parsing, name resolution and type checking
  -> desugaring and compiler intermediate representations
  -> object code (.o) and module interface (.hi)
  -> linking with libraries and the GHC runtime system
  -> native executable
  -> execute main and capture stdout, stderr and exit status
```

`ghc -XHaskell2010 -O0 -Wall Main.hs -o program` compiles a Haskell 2010 program without enabling optimisation. `-Wall` enables a set of warnings, not all possible warnings; warnings are not automatically compilation failures. `./program` runs the executable. The `.hi` file stores interface information for module compilation, whereas `.o` contains object code [4].

GHCi supports expression evaluation, type inspection and source loading. `ghci -ignore-dot-ghci` avoids loading GHCi startup files. Within GHCi, use `:load Main.hs`, `:type map`, `main`, `:reload` after an edit and `:quit` to exit. GHCi normally uses interpreted bytecode for loaded source while using precompiled libraries; it can also load object code. It still parses and type checks source. `runghc Main.hs` is a convenient source runner, not a separate interpreter that bypasses type checking [5].

## Type checking and error handling

Types are checked before execution and can often be inferred. Explicit signatures document intent and help catch inconsistent usage. Adding a `String` to an `Int` is a type error, so no program should run. A missing quote is a lexical/syntax error. These must be distinguished from exceptions occurring after successful compilation [3], [4].

Runtime failures remain possible in well-typed programs: integer division by zero, failed pattern matches, explicit `error`, invalid `read` input or I/O failures. The supplied runtime fixture reads an `Int` and computes `10 div divisor`; input `0` triggers an exception when printing forces the result. The test captures stderr and the nonzero exit code. GHCi may report an exception and continue the REPL, so compiled-process exit status is used for Task B error evidence.

Recoverable input failures can be represented by `Maybe` or `Either`; `Text.Read.readMaybe` avoids an unchecked `read`. I/O exceptions can be handled with `Control.Exception`. The platform module must preserve diagnostics instead of claiming that static typing eliminates runtime errors.

## Runtime requirements and dependencies

Compilation needs GHC, its package database and libraries, an assembler/linker and the operating-system libraries required by the selected GHC distribution. GHCi and `runghc` require the installed toolchain at execution time. Native executables use the GHC runtime system for allocation and garbage collection; required shared libraries depend on how they were linked. Do not assume a binary built for Linux ARM64 runs on macOS or on an x86-64 faculty VM [4], [6].

The Task B fixtures import only `Prelude` from the bundled `base` library. Cabal, Stack, Haskell Language Server and network package downloads are unnecessary for these checks. The official Haskell container supplies the compiler and its operating-system dependencies. The launcher needs Docker and a running Linux container engine. The Linux architecture and base-library version are recorded in the evidence.

## Handoff to Member 2

MPLab uses `"language": "haskell"`. The controller expects an executable `languages/haskell/execute`, one input JSON object and one response JSON object. Task B does not create this entry point or mark the language as integrated. Member 2 must implement it and the API restrictions separately [8].

Use `ghc` for an explicit compile phase followed by a separate executable run. Capture each phase independently. Syntax/type rejection maps to `compile_error` with null `exit_code` and `execution_time_ms`; a started program exiting nonzero maps to `runtime_error`. Program input belongs on the executable's stdin, not the JSON transport's stdin. Member 3's five concept demonstrations through MPLab and Member 4's integration tests remain separate deliverables.

## References

[1] S. Marlow, Ed., *Haskell 2010 Language Report*, ch. 1. https://www.haskell.org/onlinereport/haskell2010/haskellch1.html

[2] S. Marlow, Ed., *Haskell 2010 Language Report*, ch. 3. https://www.haskell.org/onlinereport/haskell2010/haskellch3.html

[3] S. Marlow, Ed., *Haskell 2010 Language Report*, ch. 4. https://www.haskell.org/onlinereport/haskell2010/haskellch4.html

[4] GHC Team, *GHC 9.6.7 User's Guide*, Using GHC. https://downloads.haskell.org/ghc/9.6.7/docs/users_guide/using.html

[5] GHC Team, *GHC 9.6.7 User's Guide*, Using GHCi. https://downloads.haskell.org/ghc/9.6.7/docs/users_guide/ghci.html

[6] GHC Team, *GHC 9.6.7 User's Guide*, Runtime system options. https://downloads.haskell.org/ghc/9.6.7/docs/users_guide/runtime_control.html

[7] Docker Community, *Haskell Docker Official Image*. https://hub.docker.com/_/haskell

[8] MPLab, *API_SPEC v1.1*, sections 3, 4 and 7; *Execution Controller README*. https://github.com/lollookka/MPLab/blob/main/API_SPEC.md and https://github.com/lollookka/MPLab/blob/main/controller/README.md
