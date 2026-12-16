"""Compile and run step of the MPLab C module (Group 1).

executor.py calls run_c(source_code, stdin). This file saves the code to a
temporary folder, compiles it with gcc and runs it, both inside throwaway
Docker containers (image gcc:13), then returns a dictionary describing what
happened. The keys are agreed in the "C Module Interface" tab of the Group 1
doc. executor.py turns that dictionary into the API response.

Limits from API_SPEC Section 4: 10 s compile, 5 s run, 256 MB memory,
64 KB output, no network.
"""

import os
import shutil
import signal
import subprocess
import tempfile
import time
import uuid

DOCKER_IMAGE = "gcc:13"
COMPILE_LIMIT_S = 10
RUN_LIMIT_S = 5
OUTPUT_LIMIT_BYTES = 64 * 1024
GRACE_S = 5  # extra time before the host gives up on a container that will not stop


def _sandbox_cmd(name, workdir, writable, limit_s, inner_cmd):
    """Build the docker command that runs inner_cmd in a locked-down container."""
    mount = workdir + ":/code" + ("" if writable else ":ro")
    return [
        "docker", "run", "--rm", "-i",
        "--name", name,
        "--network", "none",
        "--memory=256m", "--memory-swap=256m",
        "--cpus=1",
        "--pids-limit=64",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user", "%d:%d" % (os.getuid(), os.getgid()),
        "-v", mount,
        "-w", "/code",
        DOCKER_IMAGE,
        "timeout", "--kill-after=1", str(limit_s),
    ] + inner_cmd


def _clip(data):
    """Cut output to 64 KB and turn it into text."""
    return (data or b"")[:OUTPUT_LIMIT_BYTES].decode("utf-8", errors="replace")


def _stop_container(name):
    try:
        subprocess.run(["docker", "kill", name], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=5)
    except Exception:
        pass


def _run_in_sandbox(name, workdir, writable, limit_s, inner_cmd, stdin_bytes):
    """Run one container. Returns (exit_code or None if it hung, stdout, stderr, time in ms)."""
    cmd = _sandbox_cmd(name, workdir, writable, limit_s, inner_cmd)
    # FileNotFoundError here means Docker is not installed: let it go up to executor.py.
    proc = subprocess.Popen(cmd, cwd=workdir, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    started = time.monotonic()
    try:
        out, err = proc.communicate(input=stdin_bytes, timeout=limit_s + GRACE_S)
        code = proc.returncode
        if code is not None and code < 0:  # Python shows "killed by signal 11" as -11
            code = 128 - code             # convert to the Linux style, e.g. 139
    except subprocess.TimeoutExpired:
        _stop_container(name)
        proc.kill()
        out, err = proc.communicate()
        code = None
    elapsed_ms = int((time.monotonic() - started) * 1000)
    return code, out, err, elapsed_ms


DOCKER_FAILURE_HINTS = (
    "docker daemon",
    "docker api",
    "docker.sock",
    "could not be found in this wsl 2 distro",
)


def _check_docker_error(code, err_text, compile_step):
    """Raise if Docker itself failed, so executor.py reports internal_error.

    125 is Docker's own "could not start the container" code. During the compile
    step, gcc never prints Docker messages, so those hints also mean Docker failed.
    """
    if code == 125:
        raise RuntimeError("docker could not start the container: " + err_text.strip())
    if compile_step and code not in (0, None, 124):
        lowered = err_text.lower()
        if code in (126, 127) or any(hint in lowered for hint in DOCKER_FAILURE_HINTS):
            raise RuntimeError("docker or gcc is not available: " + err_text.strip())


def run_c(source_code, stdin):
    """Compile and run C code. Returns the 7-key dictionary from the interface tab."""
    result = {
        "compiled": False,
        "compile_errors": "",
        "timed_out": False,
        "stdout": "",
        "stderr": "",
        "exit_code": None,
        "time_ms": None,
    }
    workdir = tempfile.mkdtemp(prefix="mplab-c-")
    try:
        with open(os.path.join(workdir, "main.c"), "w", encoding="utf-8") as f:
            f.write(source_code)

        # 1. Compile (10 s). -lm links the maths library so <math.h> works.
        name = "mplab-c-compile-" + uuid.uuid4().hex[:12]
        code, out, err, _ = _run_in_sandbox(
            name, workdir, True, COMPILE_LIMIT_S,
            ["gcc", "main.c", "-o", "prog", "-lm"], b"")
        err_text = _clip(err) or _clip(out)
        _check_docker_error(code, err_text, compile_step=True)
        if code is None or code == 124:
            result["compile_errors"] = "compilation timed out after %d seconds" % COMPILE_LIMIT_S
            return result
        if code != 0:
            result["compile_errors"] = err_text or "compilation failed (exit code %d)" % code
            return result
        result["compiled"] = True

        # 2. Run (5 s), with the code folder mounted read-only.
        name = "mplab-c-run-" + uuid.uuid4().hex[:12]
        code, out, err, elapsed_ms = _run_in_sandbox(
            name, workdir, False, RUN_LIMIT_S, ["./prog"], stdin.encode("utf-8"))
        result["stdout"] = _clip(out)
        result["stderr"] = _clip(err)
        _check_docker_error(code, result["stderr"], compile_step=False)

        # timeout exits with 124, or 137 if the program ignored the stop signal.
        if code is None or code == 124 or (code == 137 and elapsed_ms >= RUN_LIMIT_S * 1000):
            result["timed_out"] = True
            return result

        if code > 128:  # killed by a signal, e.g. 139 = segfault
            try:
                note = "killed by signal " + signal.Signals(code - 128).name
                result["stderr"] = (result["stderr"] + "\n" if result["stderr"] else "") + note
            except ValueError:
                pass
        result["exit_code"] = code
        result["time_ms"] = elapsed_ms
        return result
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
