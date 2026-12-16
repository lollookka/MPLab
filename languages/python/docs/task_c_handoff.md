# Task C Interpreter Execution Handoff

Anes owns the launcher, request ingestion, the CPython runtime, input delivery, execution timing and container cleanup. Sanchay owns the final output and error handling in `result_handler.py`. Both pieces are called through `languages/python/execute` by the shared controller.

## Build and local verification

Run on Linux or WSL 2 with Bash or a POSIX shell, Python 3.10 or later on the host, and a Linux Docker engine with cgroup v2 and CPU, memory, swap and PID controllers. The image pins the CPython 3.13.18 digest verified in Task B and uses the standard library. From the repository root:

```bash
docker build -t mplab-cpython-task-c:3.13 languages/python
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=languages/python python3 -c \
  'from executor import run_request; print(run_request({"language":"python","source_code":"print(input())","stdin":"hello\n"}))'
```

Set `MPLAB_DOCKER` to the Docker CLI path if the host needs a different executable, such as `docker.exe` through WSL. The engine above is for local verification. The final faculty runtime remains subject to approval and needs the same checks on the target host.

The executor first checks syntax in an isolated container, then starts a separate fresh container to run valid source. The trusted entry point passes source and stdin separately, so the program sees stdin unchanged. The host starts the stage clock when the worker signals that it is about to compile or execute. The runtime measurement includes interpreter startup and attach-exit overhead. The syntax check has 10 seconds and execution has 5 seconds. Docker enforces 256 MiB of memory, no additional swap, half a CPU and 16 tasks. Each container has a read-only root, bounded temporary filesystems, an unprivileged UID and no external network. The transport drains both streams and retains up to 64 KiB total. Excess bytes are discarded while execution continues. The host keeps its own deadline below the controller's 30-second backstop.

## Result handler interface

Implement `result_handler.format_result(result)` as a function returning a JSON-serializable dict. The launcher already reads one JSON request, calls `run_request`, then passes its raw `ExecutionResult` to the formatter. The result handler can be developed and tested separately by constructing an `ExecutionResult` directly. It should return exactly `status`, `stdout`, `stderr`, `exit_code` and `execution_time_ms`, as specified in [MPLab API v1.1](https://github.com/lollookka/MPLab/blob/main/API_SPEC.md#7-module-contract).

| Raw field | Meaning |
| --- | --- |
| `phase` | `compile` for a failed syntax check, `run` for an attempted program run, `unsupported_language` for a different language, or `internal_error` for malformed input or a sandbox failure. |
| `stdout`, `stderr` | Captured bytes. Decode as UTF-8 with replacement for invalid bytes. The combined raw byte budget is 64 KiB. |
| `exit_code` | Real container exit code for an exited phase. It is `None` on a host-detected timeout or prior to execution. |
| `execution_time_ms` | Runtime in milliseconds for the run phase. A run timeout carries 5000. Compile and pre-run outcomes carry `None`. |
| `timed_out`, `oom_killed`, `output_truncated` | Evidence from the host, Docker and bounded capture respectively. |

Map a failed compile to `compile_error` with null exit code and timing. A run timeout maps to `timeout` with null exit code and 5000 ms. A run that Docker reports as killed for memory maps to `runtime_error`; a nonzero program exit also maps to `runtime_error`. A run with exit zero maps to `success`. Truncation alone keeps the outcome indicated by the exit or timeout. Populate a diagnostic when a compile timeout or a memory kill produces no stderr. Diagnostics from the executor itself go to the module's stderr rather than the JSON response's program stderr.

With the handler in place, run the joint check:

```bash
printf '%s' '{"language":"python","source_code":"print(input())","stdin":"hello\n"}' |
  languages/python/execute
```

Expect one JSON object, `stdout` of `"hello\n"`, a successful result, the program exit code and measured runtime. The launcher exits with code zero after writing the JSON object. Until the formatter is integrated, the launcher returns an `internal_error` explaining that the result handler is unavailable. The raw execution check above verifies Anes's part independently.
