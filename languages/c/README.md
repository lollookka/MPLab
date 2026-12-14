# C Module

**Owner:** Group 1

**Compiler:** GCC, run inside the `gcc:13` Docker image

This module runs C code for MPLab. The controller runs `languages/c/execute`, sends one request in the [API_SPEC.md](../../API_SPEC.md) Section 1 format on standard input, and receives one response in the Section 2 format on standard output, as described in the module contract (Section 7).

## Files

| File | What it does |
|---|---|
| `execute` | Launcher that starts `executor.py` |
| `executor.py` | Reads and checks the request, calls `run_c`, and builds the response |
| `runner.py` | Compiles and runs the code inside Docker and reports what happened |

## How a request is handled

1. `executor.py` checks the request. A language other than `c` returns `unsupported_language`.
2. `runner.py` saves the code as `main.c` in a temporary folder (`mplab-c-*`).
3. It compiles with `gcc main.c -o prog -lm` in a container named `mplab-c-compile-*` (10 second limit).
4. It runs `./prog` with the request's `stdin` in a container named `mplab-c-run-*` (5 second limit, code folder read-only).
5. The temporary folder is deleted, and `executor.py` returns the response.

| What happened | Status |
|---|---|
| Program finished with exit code 0 | `success` |
| gcc rejected the code, or compiling took over 10 seconds | `compile_error` |
| Program crashed or returned a non-zero exit code (a crash by signal is reported as 128 + signal, for example 139 for a segfault) | `runtime_error` |
| Program ran over 5 seconds | `timeout` |
| Docker or gcc is not available | `internal_error` |

## Sandbox limits

Both containers run with `--network none`, `--memory=256m`, `--cpus=1`, `--pids-limit=64`, a read-only filesystem, all capabilities dropped, and the host user's UID. Output is cut at 64 KB. These match API_SPEC Section 4.

## Host requirements

- Linux (or WSL) with Python 3
- Docker, with the image pulled once:
  ```bash
  docker pull gcc:13
  ```
  This is the same image the C++ module uses, so a server that already runs the C++ module needs nothing extra.

## Checking the module

From the repository root:

```bash
printf '%s' '{"language":"c","source_code":"#include <stdio.h>\nint main(){printf(\"hi\");return 0;}","stdin":""}' | languages/c/execute
```

Expected: `{"status": "success", "stdout": "hi", "stderr": "", "exit_code": 0, "execution_time_ms": ...}`
