# Haskell Module

**Owner:** Group 9
**Compiler / interpreter:** GHC / GHCi
**Task A and B contributor:** DONG MINGKANG (22121729)

## Toolchain and execution module

- [Task A language investigation](docs/language-investigation.md): paradigm, characteristics, compilation and interactive execution, types, binding, scope, errors and dependencies.
- [Task B installation and configuration](docs/installation.md): reproducible container setup, commands, manual demonstration and environment boundaries.
- [Verification launcher](toolchain/check-toolchain.sh) and [trusted fixtures](toolchain/fixtures/): successful compilation, stdin/stdout, GHCi, source execution, syntax/type rejection and runtime exception.
- [Actual execution evidence](toolchain/evidence/): logs and environment metadata from the local isolated run.

## How it runs

`execute` runs the shared Docker sandbox runner, the same one every MPLab language uses. See [languages/README.md](../README.md) for the sandbox, limits, status mapping and install steps.

- Image: `haskell:9.6.7-slim-bullseye` (official, no custom build)
- Check (10 s, failure is `compile_error`): `ghc -O0 -o prog main.hs`
- Run (5 s): `./prog`

```bash
docker pull haskell:9.6.7-slim-bullseye
python3 tests/smoke_all_languages.py haskell
```

## Task D: Concept Demonstration

**Task D Contributor:** MAO SHENGWU (22117349/1)

This section presents five Haskell example programs that demonstrate fundamental programming language concepts and functional programming features.

All examples are located in the `examples/` directory and require no standard input.

### 1. Data Types

**File:** [01_data_types.hs](examples/01_data_types.hs)

Demonstrates Haskell's static typing system and basic data types, including Int, Double, Char, String and Bool. It also illustrates integer and floating-point division.

**Expected Results:** 21, 19.99, 'A', "Haskell", True, 3 and 3.5.

### 2. Scope and Binding

**File:** [02_scope_binding.hs](examples/02_scope_binding.hs)

Demonstrates lexical scope, immutable bindings and variable shadowing. Local bindings can shadow outer bindings without modifying their original values.

**Expected Results:** 10, 20, 30 and 20.

### 3. Static Type Checking

**File:** [03_type_checking.hs](examples/03_type_checking.hs)

Demonstrates explicit type declarations, type inference and compile-time type checking.

**Expected Results:** 30, 10 and 5.0.

Uncommenting the invalid function call demonstrates a compile-time type error.

### 4. Recursion

**File:** [04_recursion.hs](examples/04_recursion.hs)

Demonstrates recursive functions, base cases and pattern matching through factorial calculation and list summation.

**Expected Results:** 1, 120, 15 and 0.

### 5. Higher-Order Functions

**File:** [05_higher_order.hs](examples/05_higher_order.hs)

Demonstrates higher-order functions using map, filter, foldl, lambda expressions and a custom function named applyTwice.

**Expected Results:**

- Original list: [1,2,3,4,5]
- Map: [2,4,6,8,10]
- Filter: [2,4]
- Fold: 15
- Lambda: [1,4,9,16,25]
- applyTwice: 11

### Running the Examples

From the `languages/haskell/` directory, each example can be executed independently using runghc:

```bash
runghc examples/01_data_types.hs
runghc examples/02_scope_binding.hs
runghc examples/03_type_checking.hs
runghc examples/04_recursion.hs
runghc examples/05_higher_order.hs
```

The examples are intended to be demonstrated through the MPLab Haskell execution module.

