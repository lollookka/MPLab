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

The module enforces 5 s run time, 10 s syntax check, 64 KB output cap, and a 256 MB Node heap limit on the host. Production deployment should align network isolation with the course VM policy (see Group 7 / Group 2 integration tests).