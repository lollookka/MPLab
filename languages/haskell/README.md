# Haskell Module

**Owner:** Group 9
**Compiler / interpreter:** GHC / GHCi
**Task A and B contributor:** DONG MINGKANG (22121729)

## Toolchain and execution module

- [Task A language investigation](docs/language-investigation.md): paradigm, characteristics, compilation and interactive execution, types, binding, scope, errors and dependencies.
- [Task B installation and configuration](docs/installation.md): reproducible container setup, commands, manual demonstration and environment boundaries.
- [Toolchain Dockerfile](toolchain/Dockerfile): GHC 9.6.7 with GHCi and runghc, running as a non-root user.
- [Verification launcher](toolchain/check-toolchain.sh) and [trusted fixtures](toolchain/fixtures/): successful compilation, stdin/stdout, GHCi, source execution, syntax/type rejection and runtime exception.
- [Actual execution evidence](toolchain/evidence/): logs and environment metadata from the local isolated run.
- [Execution module](executor.py): implements the controller's JSON contract, compiling and running one submitted program per request.

The module uses Python 3's standard library for JSON and process management; GHC compiles and runs the submitted Haskell source. The controller and module require no additional Haskell packages.

## Connect to MPLab

The module is available when `languages/haskell/execute` exists and is executable. Docker is the default sandbox; build the image from the repository root:

```sh
docker build -t mplab-haskell-toolchain:9.6.7 languages/haskell/toolchain
```

For local development with an installed GHC (such as your GHC 9.10.3), use the explicitly unsafe local mode. From the repository root, start the controller with:

```sh
MPLAB_HASKELL_SANDBOX=local controller/target/release/mplab-controller
```

In another terminal, serve the frontend and open the URL pointing to that controller:

```sh
python3 -m http.server 5500 --directory frontend
# Open http://127.0.0.1:5500/?api=http://127.0.0.1:8000/api
```

Build the controller first if needed:

```sh
cd controller && cargo build --release --locked
```

Local mode runs submitted programs as the controller's OS user. It enforces time and output limits, but does not isolate programs from host files or enforce memory and network limits. Use it only with trusted code on your own machine. For deployment, leave `MPLAB_HASKELL_SANDBOX` unset so the Docker sandbox is used. The module requires Python 3; Docker mode also requires Docker and the image above, while local mode requires `ghc` on `PATH`.

## Integration status

The controller's `GET /api/languages` discovers Haskell from the executable entry point, so no frontend or controller code changes are needed. The frontend already includes a Haskell editor template. The module follows [API_SPEC.md](../../API_SPEC.md), including the 10-second compile limit, 5-second run limit, and 64 KB output cap.

Run module tests with `python3 -m unittest discover -s languages/haskell/tests -v`. Member 3 owns the five concept examples demonstrated through MPLab. Member 4 owns end-to-end integration tests. Faculty approval and deployment verification must be recorded on the designated host.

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

