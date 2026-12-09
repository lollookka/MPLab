"""MPLab Haskell execution module.

Docker is the default sandbox. Local mode is for trusted, local development only;
submitted code then runs with the permissions of the user running the controller.
"""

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

DOCKER_IMAGE = "haskell:9.6.7-slim-bullseye"
OUTPUT_LIMIT_BYTES = 64 * 1024
SOURCE_LIMIT_BYTES = 64 * 1024
STDIN_LIMIT_BYTES = 64 * 1024
COMPILE_LIMIT_S = 10
RUN_LIMIT_S = 5
HOST_TIMEOUT_GRACE_S = 3
MALFORMED_STDERR = "MPLab haskell module: malformed request envelope"


def _response(status, stdout="", stderr="", exit_code=None, execution_time_ms=None):
    return {
        "status": status,
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": exit_code,
        "execution_time_ms": execution_time_ms,
    }


def _internal_error(message):
    return _response("internal_error", stderr=message)


def _clip(data):
    text = data[:OUTPUT_LIMIT_BYTES].decode("utf-8", errors="replace")
    if len(text.encode("utf-8")) <= OUTPUT_LIMIT_BYTES:
        return text
    low, high = 0, len(text)
    while low < high:
        middle = (low + high + 1) // 2
        if len(text[:middle].encode("utf-8")) <= OUTPUT_LIMIT_BYTES:
            low = middle
        else:
            high = middle - 1
    return text[:low]


def _docker_cmd(name, workdir, writable, limit_s, inner_cmd):
    mount = f"{workdir}:/code" + ("" if writable else ":ro")
    return [
        "docker", "run", "--rm", "-i", "--pull=never",
        "--name", name,
        "--network", "none",
        "--memory=256m",
        "--memory-swap=256m",
        "--cpus=1",
        "--pids-limit=64",
        "--read-only",
        "--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=128m",
        "--ulimit", "core=0",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-e", "HOME=/tmp",
        "-e", "TMPDIR=/tmp",
        "-v", mount,
        "-w", "/code",
        DOCKER_IMAGE,
        "timeout", "--kill-after=1", str(limit_s),
        *inner_cmd,
    ]


def _collect(stream, chunks):
    captured = 0
    while True:
        try:
            chunk = stream.read(8192)
        except OSError:
            return
        if not chunk:
            return
        remaining = OUTPUT_LIMIT_BYTES - captured
        if remaining > 0:
            kept = chunk[:remaining]
            chunks.append(kept)
            captured += len(kept)


def _kill_process_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def _kill_container(name):
    try:
        result = subprocess.run(
            ["docker", "rm", "-f", name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            timeout=5,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print(f"MPLab haskell module: timed out removing container {name}", file=sys.stderr)
        return
    except OSError as exc:
        print(f"MPLab haskell module: could not remove container {name}: {exc}", file=sys.stderr)
        return
    if result.returncode != 0 and result.stderr:
        print(result.stderr.decode("utf-8", errors="replace").strip(), file=sys.stderr)


def _run_command(command, workdir, stdin_data, timeout_s, container_name=None):
    proc = subprocess.Popen(
        command,
        cwd=workdir,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
        env={**os.environ, "GHC_ENVIRONMENT": "-", "HOME": os.environ.get("HOME", "/tmp")},
    )
    stdout_chunks = []
    stderr_chunks = []
    stdout_thread = threading.Thread(target=_collect, args=(proc.stdout, stdout_chunks), daemon=True)
    stderr_thread = threading.Thread(target=_collect, args=(proc.stderr, stderr_chunks), daemon=True)
    stdout_thread.start()
    stderr_thread.start()

    def feed_stdin():
        try:
            proc.stdin.write(stdin_data)
            proc.stdin.close()
        except BrokenPipeError:
            pass
        except OSError:
            pass

    input_thread = threading.Thread(target=feed_stdin, daemon=True)
    input_thread.start()
    started = time.monotonic()
    timed_out = False
    try:
        proc.wait(timeout=timeout_s)
    except subprocess.TimeoutExpired:
        timed_out = True
        if container_name:
            _kill_container(container_name)
        _kill_process_group(proc)
        proc.wait()
    elapsed_ms = int((time.monotonic() - started) * 1000)
    input_thread.join(timeout=1)
    stdout_thread.join(timeout=2)
    stderr_thread.join(timeout=2)
    for stream in (proc.stdin, proc.stdout, proc.stderr):
        stream.close()
    return (
        timed_out,
        None if timed_out else proc.returncode,
        b"".join(stdout_chunks),
        b"".join(stderr_chunks),
        elapsed_ms,
    )


def _tool_command(mode, container_name, workdir, writable, limit_s, tool, args):
    if mode == "local":
        return [tool, *args], None
    name = f"mplab-haskell-{container_name}-{uuid.uuid4().hex[:12]}"
    return _docker_cmd(name, workdir, writable, limit_s, [tool, *args]), name


def _run_stage(mode, stage, workdir, stdin_data, limit_s, tool, args, writable):
    name = f"{stage}-{uuid.uuid4().hex[:12]}"
    command, container_name = _tool_command(
        mode, name, workdir, writable, limit_s, tool, args
    )
    return _run_command(
        command,
        workdir,
        stdin_data,
        limit_s + (HOST_TIMEOUT_GRACE_S if mode == "docker" else 0),
        container_name,
    )


def _compile(mode, workdir):
    build_dir = os.path.join(workdir, "build")
    os.makedirs(build_dir, exist_ok=True)
    return _run_stage(
        mode,
        "compile",
        workdir,
        b"",
        COMPILE_LIMIT_S,
        "ghc",
        [
            "-v0", "-XHaskell2010", "-O0", "-fforce-recomp",
            "-outputdir", build_dir, "Main.hs", "-o", "program",
        ],
        True,
    )


def _run_program(mode, workdir, stdin_data):
    return _run_stage(
        mode, "run", workdir, stdin_data, RUN_LIMIT_S, "./program", [], False
    )


def _classify_compile(result, mode):
    timed_out, code, stdout, stderr, _ = result
    diagnostics = _clip(stdout + stderr)
    if timed_out or code == 124:
        message = diagnostics or f"Compilation exceeded the {COMPILE_LIMIT_S} second time limit"
        return _response("compile_error", stderr=message)
    if mode == "docker" and code in (125, 126, 127):
        return _internal_error(diagnostics or "Docker failed to start the Haskell compiler")
    if code != 0:
        return _response("compile_error", stderr=diagnostics or "Compilation failed")
    return None


def _classify_run(result, mode):
    timed_out, code, stdout, stderr, elapsed_ms = result
    out_text, err_text = _clip(stdout), _clip(stderr)
    if timed_out or code == 124:
        return _response("timeout", out_text, err_text, None, RUN_LIMIT_S * 1000)
    if mode == "docker" and code in (125, 126, 127):
        return _internal_error(err_text or "Docker failed to start the Haskell program")
    if code is not None and code < 0:
        signal_number = -code
        code = 128 + signal_number
        try:
            signal_name = signal.Signals(signal_number).name
        except ValueError:
            signal_name = f"signal {signal_number}"
        err_text = _clip(
            (err_text + "\n" if err_text else "").encode("utf-8")
            + f"killed by {signal_name}".encode("utf-8")
        )
    if code == 0:
        return _response("success", out_text, err_text, 0, elapsed_ms)
    return _response("runtime_error", out_text, err_text, code, elapsed_ms)


def execute(request):
    if (
        not isinstance(request, dict)
        or not isinstance(request.get("language"), str)
        or not isinstance(request.get("source_code"), str)
        or not isinstance(request.get("stdin", ""), str)
    ):
        return _internal_error(MALFORMED_STDERR)
    if request["language"] != "haskell":
        return _response("unsupported_language")

    source = request["source_code"]
    stdin_text = request.get("stdin", "")
    try:
        source_bytes = source.encode("utf-8")
        stdin_bytes = stdin_text.encode("utf-8")
    except UnicodeEncodeError:
        return _internal_error("Request contains invalid Unicode")
    if len(source_bytes) > SOURCE_LIMIT_BYTES:
        return _response("compile_error", stderr="source_code exceeds 64 KB")
    if len(stdin_bytes) > STDIN_LIMIT_BYTES:
        return _internal_error("stdin exceeds 64 KB")

    mode = os.environ.get("MPLAB_HASKELL_SANDBOX", "docker").strip().lower()
    if mode not in ("docker", "local"):
        return _internal_error("MPLAB_HASKELL_SANDBOX must be 'docker' or 'local'")

    workdir = None
    response = None
    try:
        workdir = tempfile.mkdtemp(prefix="mplab-haskell-")
        with open(os.path.join(workdir, "Main.hs"), "w", encoding="utf-8", newline="\n") as source_file:
            source_file.write(source)
        compile_result = _compile(mode, workdir)
        compile_response = _classify_compile(compile_result, mode)
        if compile_response is not None:
            response = compile_response
        else:
            run_result = _run_program(mode, workdir, stdin_bytes)
            response = _classify_run(run_result, mode)
    except FileNotFoundError as exc:
        missing = "GHC" if mode == "local" else "Docker"
        response = _internal_error(f"{missing} command not found: {exc}")
    except OSError as exc:
        response = _internal_error(f"Could not run the Haskell toolchain: {exc}")
    finally:
        if workdir is not None:
            try:
                shutil.rmtree(workdir)
            except OSError as exc:
                response = _internal_error(f"Could not clean up the Haskell work directory: {exc}")
    return response


def main():
    try:
        raw_request = sys.stdin.buffer.read(1024 * 1024 + 1)
        request = json.loads(raw_request.decode("utf-8"))
        if len(raw_request) > 1024 * 1024:
            request = None
    except (UnicodeDecodeError, json.JSONDecodeError):
        request = None
    response = execute(request)
    sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
