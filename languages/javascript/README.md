# JavaScript Module

**Owner:** Group 5

**Compiler / interpreter:** Node.js

This module receives a request in the format described in [API_SPEC.md](../../API_SPEC.md) (Section 1) and returns a response in the Section 2 format.

## Requirements

- Node.js 18+ (`node -v`)
- Run from the **repository root** (the controller sets the working directory)

## Local test

```bash
printf '%s' '{"language":"javascript","source_code":"console.log(1)","stdin":""}' | languages/javascript/execute
```

Expected: one JSON line with `"status":"success"` and `"stdout":"1\n"` (or similar).

## Install `execute` bit

```bash
git add --chmod=+x languages/javascript/execute
```

## With the controller

```bash
curl -s localhost:8000/api/execute -d '{"language":"javascript","source_code":"console.log(2)","stdin":""}'
curl -s localhost:8000/api/languages   # javascript should show "available": true
```

## Sandbox notes

Student code runs in Docker, same idea as the C++ and Ruby modules. The syntax check (`node --check`) runs on the host because it only parses the file.

- Image: `node:22-alpine`, pull it once on the VM: `docker pull node:22-alpine`
- `--network none`, `--memory=256m`, `--cpus=1`, `--pids-limit=64`, `--read-only`, `--cap-drop=ALL`
- Code folder mounted read-only, container name `mplab-js-<random>`, killed on timeout
- Limits: 10 s syntax check, 5 s run time, 64 KB output (extra output is dropped, program still finishes)
- No Docker -> `internal_error`

For local testing without Docker: `MPLAB_JS_SANDBOX=host`. This runs host Node with `--permission` (needs Node 22+) so the code can't read other files or start processes, but the network is not blocked, so don't use it on the VM.

Tests: `node --test languages/javascript/tests/test_javascript_module.js`


## Examples

Sample programs demonstrating core language concepts live in `languages/javascript/examples/`:

- `01_types_and_coercion.js` — Primitive data types (`typeof`), loose (`==`) vs. strict (`===`) equality, and explicit type conversions.
- `02_scope_and_closures.js` — Block scope (`let`/`const`) vs. function scope (`var`), lexical environments, and stateful closures.
- `03_higher_order_functions.js` — Curried predicates, callbacks, and `filter` / `map` / `reduce` pipelines.
- `04_recursion.js` — Recursive factorial and memoized Fibonacci computation.
- `05_stdin_sum.js` — Reading whitespace-delimited integers from `stdin` (`fs.readFileSync(0, "utf8")`) and printing formatted results.

Run an example through the module from the repository root:

```bash
printf '%s' '{"language":"javascript","source_code":"const fs = require(\"fs\"); const nums = fs.readFileSync(0, \"utf8\").trim().split(/\\s+/).map(Number); console.log(nums.reduce((a, b) => a + b, 0));","stdin":"10 20 30"}' | languages/javascript/execute
```

## VM verification

To verify the module on the faculty VM in Docker sandbox mode:

1. Ensure `languages/javascript/execute` is executable (`chmod +x languages/javascript/execute`) and pull the runtime image once:
   ```bash
   docker pull node:22-alpine
   ```
2. Run the automated test suite and CLI smoke test from the repository root:
   ```bash
   node --test languages/javascript/tests/test_javascript_module.js
   printf '%s' '{"language":"javascript","source_code":"console.log(1)","stdin":""}' | languages/javascript/execute
   ```
3. With the MPLab controller running, confirm language registration and execution:
   ```bash
   curl -s localhost:8000/api/languages | grep javascript
   curl -s -X POST localhost:8000/api/execute \
     -H "Content-Type: application/json" \
     -d '{"language":"javascript","source_code":"console.log(2)","stdin":""}'
   ```