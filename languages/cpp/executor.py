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
Output (stdout and stderr) is truncated to 64 KB while it is read, without
splitting a character, and decoded as UTF-8 with errors replaced.

Sandbox: each request uses one temp directory (prefix ``mplab-cpp-``,
removed afterwards) and two isolated ``gcc:13`` containers named
``mplab-cpp-compile-<hex>`` (``/code`` mounted read-write, 10 s limit) and
``mplab-cpp-run-<hex>`` (``/code`` mounted read-only, 5 s limit), with
``--network none``, ``--memory=256m --memory-swap=256m``, ``--cpus=1``,
``--pids-limit=64``, ``--read-only``, ``--tmpfs /tmp``, ``--cap-drop=ALL``,
``--security-opt=no-new-privileges``, and ``--user uid:gid``. On a host-side
timeout, ``docker kill`` terminates the container. Python 3 stdlib only.
"""

import codecs
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import uuid

DOCKER_IMAGE = "gcc:13"
OUTPUT_LIMIT_BYTES = 64 * 1024
COMPILE_LIMIT_S = 10
RUN_LIMIT_S = 5
KILL_AFTER_S = 1  # SIGKILL follows if the program ignores SIGTERM for this long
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


def _cut(text, limit):
    """Cut text to at most limit bytes of UTF-8 without splitting a character."""
    return text.encode("utf-8")[:limit].decode("utf-8", errors="ignore")


def _clip(data):
    """Decode program output and cut it to the output limit."""
    was_cut = len(data) > OUTPUT_LIMIT_BYTES
    # With final=False, a character that the cut split in half is dropped.
    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    text = decoder.decode(data[:OUTPUT_LIMIT_BYTES], final=not was_cut)
    # Each invalid byte becomes a 3-byte replacement character, so check again.
    return _cut(text, OUTPUT_LIMIT_BYTES)


WSL_DOCKER_STUB_PREFIX = "The command 'docker' could not be found in this WSL 2 distro."


def _is_wsl_docker_stub(code, out_text, err_text):
    return code == 1 and not err_text and out_text.startswith(WSL_DOCKER_STUB_PREFIX)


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
        "timeout", f"--kill-after={KILL_AFTER_S}", str(limit_s),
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


def _keep_start(pipe, kept):
    """Read a pipe to its end, keeping only the start.

    The rest is thrown away as it arrives, so a program that prints forever
    cannot fill the server's memory. One extra byte is kept so that _clip can
    tell that the output was cut.
    """
    try:
        while chunk := pipe.read1(OUTPUT_LIMIT_BYTES):
            kept += chunk[: OUTPUT_LIMIT_BYTES + 1 - len(kept)]
    except (OSError, ValueError):
        pass


def _send_stdin(pipe, data):
    try:
        pipe.write(data)
    except OSError:
        pass  # the program ended without reading all of its input
    finally:
        try:
            pipe.close()
        except OSError:
            pass


def _run_container(name, cmd, stdin_bytes, host_timeout_s):
    started = time.monotonic()
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL if stdin_bytes is None else subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    out, err = bytearray(), bytearray()
    readers = [
        threading.Thread(target=_keep_start, args=(proc.stdout, out), daemon=True),
        threading.Thread(target=_keep_start, args=(proc.stderr, err), daemon=True),
    ]
    for reader in readers:
        reader.start()
    if stdin_bytes is not None:
        threading.Thread(target=_send_stdin, args=(proc.stdin, stdin_bytes), daemon=True).start()

    timed_out = False
    try:
        proc.wait(timeout=host_timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        _kill_container(name)
        try:
            proc.kill()
            proc.wait(timeout=2)
        except (OSError, subprocess.TimeoutExpired):
            pass
    for reader in readers:
        reader.join(timeout=2)
    elapsed_ms = int((time.monotonic() - started) * 1000)
    return timed_out, (None if timed_out else proc.returncode), bytes(out), bytes(err), elapsed_ms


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
    if code == 125 or (code is not None and code < 0) or _is_wsl_docker_stub(code, out_text, err_text):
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


def _hit_run_limit(code, elapsed_ms):
    """True if `timeout` stopped the program, not the program itself.

    `timeout` returns 124 after SIGTERM, or 137 if it had to use SIGKILL. A
    program can also return 124 itself, and running out of memory gives 137, so
    the time is checked too. elapsed_ms includes container start-up, so it is
    never too short for a program that really reached the limit.
    """
    if code == 124:
        return elapsed_ms >= RUN_LIMIT_S * 1000
    if code == 128 + signal.SIGKILL:
        return elapsed_ms >= (RUN_LIMIT_S + KILL_AFTER_S) * 1000
    return False


def _run(workdir, stdin_data):
    """Run ./prog inside Docker with /code mounted read-only."""
    name = f"mplab-cpp-run-{uuid.uuid4().hex[:12]}"
    cmd = _docker_cmd(name, workdir, False, RUN_LIMIT_S, ["./prog"])
    timed_out, code, out, err, elapsed_ms = _run_container(
        name, cmd, stdin_data.encode("utf-8"), RUN_LIMIT_S + HOST_TIMEOUT_GRACE_S
    )
    out_text, err_text = _clip(out or b""), _clip(err or b"")
    if timed_out or _hit_run_limit(code, elapsed_ms):
        return _response("timeout", out_text, err_text, None, RUN_LIMIT_S * 1000)
    if (
        code == 125
        and ("docker:" in err_text.lower() or "cannot connect to the docker daemon" in err_text.lower())
    ) or (code is not None and code < 0):
        return _internal_error(err_text or "MPLab cpp module: docker failed to run container")
    if code == 0:
        return _response("success", out_text, err_text, 0, elapsed_ms)
    if code > 128:
        try:
            note = "killed by signal %s" % signal.Signals(code - 128).name
            if err_text:
                note = "\n" + note
            err_text = _cut(err_text, OUTPUT_LIMIT_BYTES - len(note)) + note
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
