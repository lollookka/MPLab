"""MPLab C++ execution module (Group 2).

The whole module in one file. It reads ONE JSON request
``{language, source_code, stdin}`` from stdin (the controller pipes it
through ``languages/cpp/execute``, controller/DESIGN.md §5.4), compiles the
source with ``g++`` and runs the binary inside throwaway ``gcc:13`` Docker
containers, and writes exactly ONE JSON response ``{status, stdout, stderr,
exit_code, execution_time_ms}`` (API_SPEC §2/§3) to stdout, then exits 0. The
module's own diagnostics go to stderr (DESIGN.md §5.7), never to stdout.

Statuses (API_SPEC §3): ``success``, ``compile_error``, ``runtime_error``,
``timeout``, ``unsupported_language``, ``internal_error``.
``exit_code``/``execution_time_ms`` are null for ``compile_error``,
``unsupported_language`` and ``internal_error``. A program killed by a
signal reports ``exit_code = 128 + signal number`` (DESIGN.md §9:
SIGKILL/OOM -> 137, SIGSEGV -> 139, SIGABRT -> 134) with a
``killed by signal SIGxxx`` line appended after the program's own stderr. A
run timeout reports ``exit_code = null`` and ``execution_time_ms = 5000``.
Output (stdout and stderr) is truncated to 64 KB and decoded as UTF-8 with
errors replaced.

Sandbox: each request uses one temp directory (prefix ``mplab-cpp-``,
removed afterwards) and two isolated ``gcc:13`` containers named
``mplab-cpp-compile-<hex>`` (``/code`` mounted read-write, 10 s limit) and
``mplab-cpp-run-<hex>`` (``/code`` mounted read-only, 5 s limit), with
``--network none``, ``--memory=256m --memory-swap=256m``, ``--cpus=1``,
``--pids-limit=64``, ``--read-only``, ``--tmpfs /tmp``, ``--cap-drop=ALL``,
``--security-opt=no-new-privileges``, and ``--user uid:gid``. On a host-side
timeout, ``docker kill`` terminates the container. Python 3 stdlib only.
"""

import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid

DOCKER_IMAGE = "gcc:13"
OUTPUT_LIMIT_BYTES = 64 * 1024
COMPILE_LIMIT_S = 10
RUN_LIMIT_S = 5
HOST_TIMEOUT_GRACE_S = 5.0
MALFORMED_STDERR = "MPLab cpp module: malformed request envelope"


def _response(status, stdout="", stderr="", exit_code=None, execution_time_ms=None):
    return {
        "status": status,
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": exit_code,
        "execution_time_ms": execution_time_ms,
    }


def _internal_error(stderr):
    return _response("internal_error", stderr=stderr)


def _clip(data):
    return data[:OUTPUT_LIMIT_BYTES].decode("utf-8", errors="replace")


def _is_docker_unavailable(out_text, err_text):
    combined = f"{out_text}\n{err_text}".lower()
    return (
        "could not be found in this wsl 2 distro" in combined
        or "cannot connect to the docker daemon" in combined
    )


def _docker_cmd(name, workdir, writable, limit_s, inner_cmd):
    mount = f"{workdir}:/code" + ("" if writable else ":ro")
    return [
        "docker", "run", "--rm", "-i",
        "--name", name,
        "--network", "none",
        "--memory=256m",
        "--memory-swap=256m",
        "--cpus=1",
        "--pids-limit=64",
        "--read-only",
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--ulimit", "core=0",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-v", mount,
        "-w", "/code",
        DOCKER_IMAGE,
        "timeout", "--kill-after=1", str(limit_s),
        *inner_cmd,
    ]


def _kill_container(name):
    try:
        subprocess.run(
            ["docker", "kill", name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
    except Exception:
        pass


def _run_container(name, cmd, stdin_bytes, host_timeout_s):
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL if stdin_bytes is None else subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    timed_out = False
    started = time.monotonic()
    try:
        out, err = proc.communicate(input=stdin_bytes, timeout=host_timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_container(name)
        try:
            proc.kill()
        except OSError:
            pass
        try:
            out, err = proc.communicate(timeout=2)
        except subprocess.TimeoutExpired:
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
            for pipe in (proc.stdin, proc.stdout, proc.stderr):
                if pipe is not None:
                    try:
                        pipe.close()
                    except OSError:
                        pass
            out, err = b"", b""
    elapsed_ms = int((time.monotonic() - started) * 1000)
    return timed_out, (None if timed_out else proc.returncode), out, err, elapsed_ms


def _compile(workdir):
    """Compile main.cpp inside Docker. Returns None on success, else response."""
    name = f"mplab-cpp-compile-{uuid.uuid4().hex[:12]}"
    cmd = _docker_cmd(name, workdir, True, COMPILE_LIMIT_S, ["g++", "main.cpp", "-o", "prog"])
    timed_out, code, out, err, _ = _run_container(
        name, cmd, None, COMPILE_LIMIT_S + HOST_TIMEOUT_GRACE_S
    )
    if not timed_out and code == 0:
        return None
    out_text, err_text = _clip(out or b""), _clip(err or b"")
    if code == 125 or (code is not None and code < 0) or _is_docker_unavailable(out_text, err_text):
        return _internal_error(
            err_text or out_text or "MPLab cpp module: docker failed to start compile container"
        )
    if timed_out or code == 124:
        return _response(
            "compile_error",
            stderr=err_text or f"compilation timed out after {COMPILE_LIMIT_S} seconds",
        )
    return _response(
        "compile_error",
        stderr=err_text or f"compilation failed (exit code {code})",
    )


def _run(workdir, stdin_data):
    """Run ./prog inside Docker with /code mounted read-only."""
    name = f"mplab-cpp-run-{uuid.uuid4().hex[:12]}"
    cmd = _docker_cmd(name, workdir, False, RUN_LIMIT_S, ["./prog"])
    timed_out, code, out, err, elapsed_ms = _run_container(
        name, cmd, stdin_data.encode("utf-8"), RUN_LIMIT_S + HOST_TIMEOUT_GRACE_S
    )
    out_text, err_text = _clip(out or b""), _clip(err or b"")
    if timed_out or code == 124:
        return _response("timeout", out_text, err_text, None, RUN_LIMIT_S * 1000)
    if (
        (code == 125 and "docker:" in err_text.lower())
        or (code is not None and code < 0)
        or _is_docker_unavailable(out_text, err_text)
    ):
        return _internal_error(
            err_text or out_text or "MPLab cpp module: docker failed to run container"
        )
    if code == 0:
        return _response("success", out_text, err_text, 0, elapsed_ms)
    if code > 128:
        try:
            sig_name = signal.Signals(code - 128).name
            err_text = (err_text + "\n" if err_text else "") + "killed by signal %s" % sig_name
        except ValueError:
            pass
    return _response("runtime_error", out_text, err_text, code, elapsed_ms)


def execute(request):
    if (
        not isinstance(request, dict)
        or not isinstance(request.get("language"), str)
        or not isinstance(request.get("source_code"), str)
        or not isinstance(request.get("stdin", ""), str)
    ):
        return _internal_error(MALFORMED_STDERR)
    if request["language"] != "cpp":
        return _response("unsupported_language")

    workdir = tempfile.mkdtemp(prefix="mplab-cpp-")
    try:
        with open(os.path.join(workdir, "main.cpp"), "wb") as f:
            f.write(request["source_code"].encode("utf-8"))
        err_resp = _compile(workdir)
        if err_resp is not None:
            return err_resp
        return _run(workdir, request.get("stdin", ""))
    except FileNotFoundError:
        return _internal_error("MPLab cpp module: docker not found")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def main():
    try:
        request = json.loads(sys.stdin.buffer.read())
    except Exception:
        request = None
    try:
        response = execute(request)
    except Exception as exc:  # never leak a traceback into a response
        response = _internal_error("MPLab cpp module: %s" % (exc,))
    sys.stdout.buffer.write((json.dumps(response) + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
