# Task B: PHP Installation, Configuration and Sandbox Setup Guide

- **Course:** WIF3010 Programming Language Paradigms (Semester 1, 2026/2027, Universiti Malaya)
- **Project:** MPLab — Multi-Language Programming Lab
- **Group:** Group 8 (Crashouts)
- **Primary Owners:** Khaira Nafisa Binti Mohamed Fuad (`S2197634`, Toolchain & Deployment / VM Lead) & Aqmal Iman Bin Asmadi Yusri (`22002569`, PHP Runner Developer)
- **Module Files:** [`languages/php/Dockerfile`](../Dockerfile), [`languages/php/execute`](../execute), [`languages/php/runner.py`](../runner.py), [`languages/php/test_runner.py`](../test_runner.py) (merged in PR #3, commit `d92726d`, 7 December 2026)

---

## 1. Environment Overview and Verification Boundary

Group 8 strictly distinguishes three execution environments so local verification is never confused with the production faculty VM:

| Environment | Host / Image | PHP CLI Version | Status |
| --- | --- | --- | --- |
| **Local Developer Machine** | Windows x64, Python 3.12.14, portable PHP CLI | PHP `8.5.12` (NTS Visual C++ 2022 x64, Zend Engine `v4.5.12`) | **Verified** (direct CLI checks, 10/10 `test_runner.py`, 15/15 QA suite) |
| **Approved Docker Sandbox (Cloud Shell)** | Google Cloud Shell Linux Docker + `mplab-php:local` (`python:3.12-slim-bookworm`) | PHP `8.2.36` (Debian Bookworm `php-cli`) | **Verified 3 Dec 2026** (`MPLab-cloud-test.TDmZNj.log`, `GET /api/languages` + 4/4 `POST /api/execute` PASS) |
| **FSKTM Faculty VM** | Faculty Linux VM coordinated by Group 10 & Faculty IT | `mplab-php:local` (Debian Bookworm `php-cli`) | **Pending Group 10 / Faculty IT VM access** |

> **Security rule (Project Brief §9):** Bare host PHP CLI installation is used only for Task B toolchain verification and trusted local developer testing. All untrusted student code in MPLab **must** execute through `languages/php/execute` inside the disposable Docker sandbox.

---

## 2. Debian / Ubuntu PHP CLI Installation (Bare-Metal Toolchain Check)

To install the PHP command-line interpreter on a Debian or Ubuntu Linux host where package installation is permitted:

```sh
sudo apt-get update
sudo apt-get install -y php-cli
```

Record the installed runtime version, configuration files, and compiled extensions:

```sh
php -v
php --ini
php -m
```

### 2.1 Direct Three-Case CLI Verification

From the repository root, verify normal execution with `stdin`, syntax error rejection (`-l`), and runtime error handling (`-f`) using deterministic flags (`-n` skips local `php.ini` files; `-d display_errors=stderr -d log_errors=0` routes all diagnostics cleanly to `stderr`):

```sh
printf '7\n' | php -n -d display_errors=stderr -d log_errors=0 -f languages/php/examples/success.php
php -n -d display_errors=stderr -d log_errors=0 -l languages/php/examples/syntax_error.php
php -n -d display_errors=stderr -d log_errors=0 -f languages/php/examples/runtime_error.php
```

**Live verified local results (PHP 8.5.12 CLI, 18 November & 16 December 2026):**

| Example | Mode | Input (`stdin`) | Observed Output / Diagnostic | Exit Code |
| --- | --- | --- | --- | --- |
| [`success.php`](../examples/success.php) | `-f` | `7\n` | `Double of 7 is 14` (`stdout`) | `0` |
| [`syntax_error.php`](../examples/syntax_error.php) | `-l` | *(none)* | `Parse error: syntax error, unexpected token "echo", expecting "," or ";" in ...syntax_error.php on line 3` (`stderr`) | `255` |
| [`runtime_error.php`](../examples/runtime_error.php) | `-f` | *(none)* | `Fatal error: Uncaught DivisionByZeroError: Division by zero in ...runtime_error.php:3` + stack trace (`stderr`) | `255` |

> **Why line 3 for `syntax_error.php`?** The missing semicolon is at the end of line 2 (`echo "First statement"`), so PHP's parser detects the unexpected `echo` token at line 3 and halts before any code executes.

---

## 3. Docker Sandbox Image Build and Launcher Setup

### 3.1 Container Image (`languages/php/Dockerfile`)

The production sandbox image installs only `coreutils` (for GNU `timeout`) and `php-cli` on top of `python:3.12-slim-bookworm`:

```dockerfile
FROM python:3.12-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends coreutils php-cli \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY runner.py /app/runner.py
USER 65534:65534
ENTRYPOINT ["timeout", "--kill-after=1s", "22s", "python3", "/app/runner.py", "--api"]
```

### 3.2 Building and Smoke-Testing the Image

On a POSIX host with an approved Linux Docker engine, run from the repository root:

```sh
docker build -t mplab-php:local languages/php
chmod +x languages/php/execute
printf '%s' '{"language":"php","source_code":"<?php echo 2 * (int) fgets(STDIN);","stdin":"7\n"}' | languages/php/execute
```

Expected stdout (one JSON line, exit code `0`, empty module stderr):

```json
{"status": "success", "stdout": "14", "stderr": "", "exit_code": 0, "execution_time_ms": 45}
```

*(The exact `execution_time_ms` varies slightly by host hardware.)*

### 3.3 Git Executable Bit and Line-Ending Hygiene

Group 2's Rust execution controller (`controller/`) only marks PHP as `"available": true` on `GET /api/languages` when `languages/php/execute` exists and has execute permissions (`0o111`). Whenever `languages/php/execute` is edited:

1. Preserve **LF** (`\n`) line endings (CRLF causes `/bin/sh^M: bad interpreter` on Linux).
2. Ensure Git records mode `100755`:
   ```sh
   git add --chmod=+x languages/php/execute
   ```

---

## 4. Exact Sandbox Flags and Resource Limits

Every request forwarded by the controller invokes [`languages/php/execute`](../execute), which spawns a fresh disposable container named `mplab-php-XXXXXXXXXX` (generated via `mktemp -d "${TMPDIR:-/tmp}/mplab-php-XXXXXXXXXX"` and immediately removed with `rmdir` so only the unique name is used, matching [API_SPEC.md §7](../../../API_SPEC.md#7-module-contract)).

### 4.1 Complete Sandbox Control Matrix

| Layer | Exact Flag / Setting | Source File | Purpose & Protection |
| --- | --- | --- | --- |
| **Disposable lifecycle** | `--rm -i --pull=never --name "$job_name"` | `execute` | Auto-removes container on exit; reads JSON request over `stdin`; blocks registry pulls; unique `mplab-php-*` name supports parallel jobs. |
| **Network isolation** | `--network none` | `execute` | Disables all network interfaces except loopback; blocks outbound sockets, remote `include`/`fopen`, and lateral VM access. |
| **Immutable root FS** | `--read-only` | `execute` | Mounts the container root filesystem read-only so student code cannot alter `/app/runner.py` or OS binaries. |
| **Bounded scratch space** | `--tmpfs /tmp:rw,noexec,nosuid,nodev,size=16m,mode=1777` | `execute` | Provides a 16 MiB in-memory `/tmp` for `TemporaryDirectory(prefix="mplab-php-")` while blocking binary execution (`noexec`), setuid (`nosuid`), and device nodes (`nodev`). |
| **Unprivileged identity** | `--user 65534:65534` and `USER 65534:65534` | `execute`, `Dockerfile` | Runs as unprivileged `nobody:nogroup` UID/GID both in image metadata and at container launch. |
| **Privilege hardening** | `--cap-drop ALL --security-opt no-new-privileges` | `execute` | Strips all Linux kernel capabilities and prevents privilege escalation. |
| **Process limit** | `--pids-limit 32` | `execute` | Caps total processes/threads inside the container to defeat fork bombs. |
| **Memory & zero swap** | `--memory=256m --memory-swap=256m` + `MAX_MEMORY_MB = 256` (`-d memory_limit=256M`) | `execute`, `runner.py` | Enforces a hard 256 MiB RAM limit with zero swap expansion, aligned with PHP's internal allocator and API_SPEC §4; POSIX signal kills (negative `exit_code`) are normalised via `128 - exit_code` (`runner.py` L135–L136, e.g., SIGKILL `-9` -> `137`). |
| **CPU quota** | `--cpus=1` | `execute` | Caps execution to one logical CPU core so infinite loops cannot starve the host. |
| **Outer container timeout** | `timeout --kill-after=1s 22s python3 /app/runner.py --api` | `Dockerfile` | Hard 22-second container wall-clock cap (+1 s SIGKILL grace), safely ahead of Group 2 controller's 30-second backstop. |
| **Lint & run timeouts** | `LINT_TIMEOUT_SECONDS = 10`, `MAX_RUN_MS = 5_000` | `runner.py` | Enforces 10 s compile/syntax cap (`compile_error`, preserving `lint_error or lint_out` at `runner.py` L102) and 5 s execution cap (`timeout`), killing the POSIX process group with `os.killpg(..., SIGKILL)`. |
| **Output size cap & error fallback** | `MAX_OUTPUT_BYTES = 64 * 1024` (`65,536` bytes) + `internal_error` guard (`runner.py` L147–L153) | `runner.py` | Caps combined UTF-8 `stdout + stderr` at 64 KiB, reserving `stderr` bytes first so output floods cannot hide diagnostics; strips temp paths to `main.php`; catches `(OSError, ValueError)` returning `internal_error` with exit `0` in `--api` mode (or exit `1` in internal mode). |

### 4.2 Rootful vs Rootless Docker Note

Because `languages/php/execute` streams the JSON payload over `stdin` (`docker run --rm -i`) and creates its temporary directory inside the container's `--tmpfs /tmp` rather than bind-mounting a host `0700` directory, it avoids host-UID bind-mount permission issues. On hosts running rootless Docker, ensure **cgroup v2** with systemd CPU/memory/PID delegation is enabled so `--memory=256m`, `--pids-limit 32`, and `--cpus=1` are enforced by the kernel (see also Group 2's [`controller/DEPLOYMENT.md`](../../../controller/DEPLOYMENT.md)).

---

## 5. Local Developer Testing (Without Docker)

Developers working on Windows, macOS, or Linux can test `runner.py` and the 10-case unit test suite directly with a trusted local PHP CLI binary by setting `MPLAB_PHP_BIN` (defaults to `php` on `PATH`):

**POSIX (Linux / macOS / WSL):**

```sh
export MPLAB_PHP_BIN=/usr/bin/php
python3 languages/php/test_runner.py -v
printf '%s' '{"language":"php","source_code":"<?php echo 2 * (int) fgets(STDIN);","stdin":"7\n"}' \
  | python3 languages/php/runner.py --api
```

**Windows PowerShell:**

```powershell
$env:MPLAB_PHP_BIN = "path\to\php.exe"
python languages/php/test_runner.py -v
'{"language":"php","source_code":"<?php echo 2 * (int) fgets(STDIN);","stdin":"7\n"}' | python languages/php/runner.py --api
```

> **Legacy note:** `languages/php/runner.sh` invokes `runner.py` without `--api` (exposing the early local draft schema `{phase, stdout, stderr, exit_code, timed_out, duration_ms}`) for backwards compatibility with internal fixtures. Never invoke `runner.py` or `runner.sh` directly on untrusted student code in production.

---

## 6. FSKTM Faculty VM Verification Checklist (Pending VM Access)

> **Status: PENDING — NOT YET EXECUTED ON FSKTM FACULTY VM.**
> Live faculty VM credentials and deployment scheduling are coordinated by Group 10 and FSKTM IT. No VM results are fabricated or claimed here. Once VM access opens, **Khaira Nafisa (`S2197634`)** and **Aqmal Iman (`22002569`)** will execute Steps 1–5 below under the approved VM service user (e.g., `mplab`) inside `/srv/mplab` and record the real outputs for the Group Technical Report and Group 7 QA sign-off.

### Step 1 — Host & Repository Pre-Flight (Khaira)

```sh
cd /srv/mplab
git rev-parse --short HEAD
ls -l languages/php/execute
docker info --format 'OS={{.OSType}} cgroup={{.CgroupVersion}} driver={{.CgroupDriver}}'
```

Verify `languages/php/execute` has `-rwxr-xr-x` (`+x`), `OS=linux`, and `cgroup=2`.

### Step 2 — Build Image & Capture Container PHP Identity (Khaira)

```sh
docker build -t mplab-php:local languages/php
docker run --rm --pull=never --entrypoint sh mplab-php:local -c 'php -v && php --ini && php -n --ini && php -m'
```

Save the exact `php -v` version line (Debian Bookworm `php-cli`), record the standard Debian INI paths printed by `php --ini`, and confirm that `php -n --ini` (matching `runner.py` line 32) reports `(none)` for loaded configuration files.

### Step 3 — Direct Sandbox Launcher Smoke Test (Khaira)

```sh
printf '%s' '{"language":"php","source_code":"<?php echo 2 * (int) fgets(STDIN);","stdin":"7\n"}' \
  | languages/php/execute
```

Expect `{"status": "success", "stdout": "14", "stderr": "", "exit_code": 0, "execution_time_ms": ...}`.

### Step 4 — Sandbox Security & Boundary Verification (`TC-16`, `TC-17`, `TC-18`) (Khaira)

```sh
# TC-16: 256 MB memory limit / OOM (expect status="runtime_error", OOM message or exit_code=137)
printf '%s' '{"language":"php","source_code":"<?php $s = str_repeat(\"A\", 300 * 1024 * 1024); echo strlen($s);","stdin":""}' \
  | languages/php/execute

# TC-17: Network isolation (expect status="success" and stdout starting with "BLOCKED:", never "LEAK")
printf '%s' '{"language":"php","source_code":"<?php $fp = @fsockopen(\"1.1.1.1\", 80, $e, $s, 2); echo $fp ? \"LEAK\" : \"BLOCKED:$e\";","stdin":""}' \
  | languages/php/execute

# TC-18a: Read-only root filesystem (expect status="success", stdout="ROFS_OK")
printf '%s' '{"language":"php","source_code":"<?php echo (@file_put_contents(\"/app/hack.txt\", \"x\") === false) ? \"ROFS_OK\" : \"WRITE_LEAK\";","stdin":""}' \
  | languages/php/execute

# TC-18b: Zero stray containers left behind (expect completely empty output)
docker ps -aq --filter "name=^mplab-php-"
```

### Step 5 — Live Controller Integration & Concurrency Check (Aqmal)

With Group 2's `mplab-controller` running on `http://127.0.0.1:8000`:

```sh
curl -s http://127.0.0.1:8000/api/languages
python3 controller/tests/integration_check.py --url http://127.0.0.1:8000 --lang php --concurrency 4
docker ps -aq --filter "name=^mplab-php-"
```

Also run Group 8's external 16-check HTTP QA script `g8_php_diagnostics_qa_suite.py` (stored in Group 8's Teams QA pack, outside `lollookka/MPLab`) once staged on the VM, passing `--repo /srv/mplab` explicitly:

```sh
python3 g8_php_diagnostics_qa_suite.py --repo /srv/mplab --mode http --base-url http://127.0.0.1:8000
```

Hand all captured transcripts to **Norfhazleyn Maryam (`22002638`)** for Group 7 sign-off.

### Evidence Readiness Tracker

| Verification Item | Owner | Local / Cloud Shell | FSKTM Faculty VM |
| --- | --- | --- | --- |
| Direct CLI 3-case check (`success`, `syntax_error`, `runtime_error`) | Khaira | Verified (PHP 8.5.12 Windows) | Pending VM access |
| `docker build -t mplab-php:local languages/php` + `php -v` | Khaira | Verified (PHP 8.2.36 Cloud Shell, 3 Dec) | Pending VM access |
| `GET /api/languages` + 4/4 `POST /api/execute` via G2 controller | Aqmal / Niu Bingkun | Verified (Cloud Shell `4efd4ae`, 3 Dec) | Pending VM access |
| `TC-16` (256 MB OOM), `TC-17` (network block), `TC-18` (ROFS + 4x concurrency + cleanup) | Khaira / Aqmal | Ready (commands scripted above) | Pending VM access |
