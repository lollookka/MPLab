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