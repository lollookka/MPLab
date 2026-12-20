# MPLab PHP Runner

**Owner:** Group 8 (Crashouts) — Niu Bingkun (`22090512`, Leader/Diagnostics), Khaira Nafisa Binti Mohamed Fuad (`S2197634`, Toolchain/VM), Aqmal Iman Bin Asmadi Yusri (`22002569`, PHP Runner), Abdul Aliff Ammar Bin Abdul Khalid (`22002566`, Task D Examples), Norfhazleyn Maryam Binti Syamsuddin (`22002638`, Testing/Docs)

The MPLab controller starts `languages/php/execute` from the repository root. It writes one UTF-8 JSON request to the launcher’s stdin and closes the stream. The launcher runs one PHP job in a disposable Docker container. The module prints a single public API v1 response to stdout. Module logs go to stderr. The controller can forward the response directly.

The request contains `language: "php"`, `source_code` and `stdin`. The response contains `status`, `stdout`, `stderr`, `exit_code` and `execution_time_ms`. The runner checks the syntax with `php -l` before evaluating the program.

| Result | Public API status |
| --- | --- |
| Syntax rejected or lint exceeded 10 seconds | `compile_error` with null exit code and execution time |
| Execution reached the 5-second limit | `timeout` with null exit code and execution time of 5000 ms |
| Program exited with code 0 | `success` |
| Program exited with a nonzero code | `runtime_error` |
| Request contains a `language` other than `"php"` | `unsupported_language` with null exit code and execution time |
| Request could not be read or PHP CLI could not start | `internal_error` with null exit code and execution time |

## Documentation

| Document | Task | Summary |
| --- | :---: | --- |
| [`docs/investigation.md`](docs/investigation.md) | Task A | PHP paradigms and characteristics, Zend Engine opcode execution pipeline, dynamic typing/binding/scope, type checking and `Throwable` error hierarchy, runtime requirements |
| [`docs/installation.md`](docs/installation.md) | Task B | Debian/Ubuntu PHP CLI setup, Docker image build, exact sandbox security flags (`Dockerfile`, `execute`, `runner.py`), local developer tests, and pending FSKTM VM verification checklist |
| [`docs/task_d_examples.md`](docs/task_d_examples.md) | Task D | Explanations, source listings, and live verified `runner.py --api` outputs for all five course concept programs and two diagnostic error demos |
| [`docs/test_report.md`](docs/test_report.md) | Task E | Consolidated QA report covering 10/10 unit tests, 3 Dec Cloud Shell Docker + Group 2 controller integration, 15/15 automated QA suite, and pending FSKTM VM (`TC-16..TC-18`) & Group 7 sign-off |

## Run in the approved environment

Use a POSIX host with approved Docker access. The image contains Python and PHP CLI. Each job runs as an unprivileged user (`65534:65534`) with no network (`--network none`), no host mounts, a read-only root filesystem (`--read-only`) and 16 MiB non-executable writable temporary space (`--tmpfs /tmp`). The launcher caps the container at one CPU (`--cpus=1`), 256 MiB RAM with zero swap (`--memory=256m --memory-swap=256m`) and 32 processes (`--pids-limit 32`). The runner caps the combined `stdout` and `stderr` at 64 KiB (reserving `stderr` first). The image gives each job a 22-second overall deadline (`timeout --kill-after=1s 22s`), ahead of the controller’s 30-second backstop.

From the repository root:

```sh
docker build -t mplab-php:local languages/php
chmod +x languages/php/execute
printf '%s' '{"language":"php","source_code":"<?php echo 2 * (int) fgets(STDIN);","stdin":"7\n"}' | languages/php/execute
```

Expect `status: "success"`, `stdout: "14"` and `exit_code: 0`. Repeat through the controller’s `POST /api/execute` endpoint after starting it with this repository as `MPLAB_ROOT`. Verify normal output, syntax error, runtime error, timeout and the container memory limit in the approved environment before release (see [`docs/installation.md`](docs/installation.md#6-fsktm-faculty-vm-verification-checklist-pending-vm-access) for the pending FSKTM VM checklist). Record the executable bit with `git add --chmod=+x languages/php/execute` and keep LF line endings for the shell script.

## Test the module locally

Run `python3 languages/php/test_runner.py` from the repository root with PHP CLI available. `MPLAB_PHP_BIN` can point to a trusted local PHP executable. The tests and `runner.py --api` can run with the included examples on a developer machine. Send student submissions through `execute` in the approved sandbox. The older `runner.sh` continues to expose the local draft format for existing callers.

The [example programs](examples/README.md) include five course demonstrations and two error cases (documented in detail in [`docs/task_d_examples.md`](docs/task_d_examples.md)). The [API test requests](examples/api-test-cases.json) cover a successful run, a syntax error and a runtime error.

References: [MPLab API specification](../../API_SPEC.md), [execution controller README](../../controller/README.md), and [Group 8 execution diagnostics](../../services/diagnostics/README.md).
