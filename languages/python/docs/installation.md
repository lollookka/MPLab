# Task B CPython Installation and Verification

**WIF3010 · MPLab Group 4 (Team Fahh) · Maredu Anes**

**Verification date:** 5 December 2026 (MYT)

Task B verified **CPython 3.13.18** on a local Linux Docker engine from Ubuntu 26.04.1 LTS under WSL 2. This follows the Python 3.13 development target in the [Python module README](../README.md). The Windows CPython 3.14.10 demonstrations in [Task A](investigation.md) and the earlier 3.14.10 prototype remain separate evidence. Group 10 and faculty IT still need to confirm the runtime and sandbox for the faculty VM.

## Local installation

The shell needs Bash, basic Linux command-line tools, and the Docker CLI connected to a Linux engine with **cgroup v2** and working CPU, memory, swap and PID controllers. On Windows, start Docker Desktop with its WSL 2 engine and enable integration for your Ubuntu distribution. On an approved Linux host, use Docker Engine provided by the administrator. CPython is installed in the image. The checks need only Python’s standard library and the image’s GNU `timeout` utility.

Open a Bash shell at the repository root. Pull the exact [Docker Official Python image](https://hub.docker.com/_/python/) used in verification:

```bash
docker info --format 'OS={{.OSType}} cgroup={{.CgroupVersion}} driver={{.CgroupDriver}}'
IMAGE='docker.io/library/python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3'
docker pull "$IMAGE"
docker run --rm --pull=never --network=none --read-only "$IMAGE" python --version
```

The version probe prints `Python 3.13.18`. The image digest fixes the runtime used by the evidence. The host’s `python3 --version` may differ because these commands invoke the interpreter inside the image.

## Run the verification checks

```bash
set -o pipefail
bash languages/python/tests/verify_cpython.sh | tee task-b-verification.txt
```

The script runs fixed commands in disposable containers with a read-only root, a writable 16 MiB temporary filesystem, network mode `none`, an unprivileged UID, zero added swap, and limits on CPU, memory and processes. It records stdout, stderr and process exit status.

The timeout check verifies that GNU `timeout` stops a process after the configured five-second period. Full MPLab timeout classification and JSON response handling will be verified as part of Task C.

When invoking Windows Docker from WSL directly, set `DOCKER_BIN` to the full Linux path to `docker.exe` before running the script.

| Check | Verified result |
| --- | --- |
| Interpreter identity | `CPython 3.13.18`, exit 0 |
| Successful run and standard library | JSON input parsed in the probe and `Result: 30` printed, exit 0 |
| Stdin and stdout | Two input lines, `7` and `8`, produced `Sum: 15`, exit 0 |
| Syntax error | No stdout, `SyntaxError` on stderr, exit 1 |
| Runtime error | `Started` on stdout, `ZeroDivisionError` on stderr, exit 1 |
| Container settings | Half a CPU, 268,435,456 bytes of memory, zero additional swap, 16 tasks, loopback only, read-only root and writable scratch space |
| Timeout and cleanup | A sleeping probe was stopped by the five-second timeout with exit 124. No containers from the check remained. |

[Full verification transcript](task_b_evidence/verification.txt) · [Verification screenshot](task_b_evidence/verification.png)

## Faculty VM and Task C handoff

Group 10 and faculty IT need to confirm the Linux host, CPython version and allowed isolation runtime. If Docker is approved, use the runner account and cgroup configuration approved for the VM. With rootless Docker, resource enforcement requires cgroup v2 and systemd delegation. Repeat the smoke checks under the runner account and record the actual host and image version. [Docker rootless resource requirements](https://docs.docker.com/engine/security/rootless/tips/#limiting-resources)

Task C will connect this runtime to the [MPLab module contract](../../../API_SPEC.md#7-module-contract). The controller calls `languages/python/execute` and expects one JSON result on stdout. The contract allows 10 seconds for syntax checking, 5 seconds for execution, a 256 MB memory budget, 64 KB of output, and a 30-second total response deadline. Network access is blocked. The smoke checks use Docker’s `256m` setting, which represents 256 MiB (268,435,456 bytes). This is the container memory limit used for local verification. The recorded exit codes describe direct interpreter and timeout-tool behavior, not the final MPLab API response statuses. Task C will implement the translation of execution outcomes into MPLab statuses and enforce the output and controller response limits.
