"""Part 1: the runner.

Writes the submitted program to a unique temp dir, runs SWI-Prolog in a
locked-down Docker container with the API_SPEC limits, collects output,
and always cleans up (container and temp dir). It does not decide the
status; it hands a RunResult to mapping.py.
"""

import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import uuid

from contract import (
    CONTAINER_SOURCE_PATH,
    DEFAULT_IMAGE,
    HOST_GRACE_S,
    MEMORY_LIMIT,
    NO_MAIN_EXIT_CODE,
    NO_MAIN_MARKER,
    OUTPUT_LIMIT_BYTES,
    RUN_LIMIT_S,
    RunResult,
)

# A program that starts itself with ":- initialization(main)." or
# ":- initialization(main, main)." must not get a second "-g main".
# The frontend template and the controller's integration check both use
# this style.
_INIT_MAIN = re.compile(r"^[ \t]*:-[ \t]*initialization\(\s*main\s*[,)]", re.MULTILINE)

# Runs after loading, before main. Stops with a clear message when there is
# no main/0 to call (otherwise swipl prints a confusing main/1 error).
_ENTRY_CHECK = (
    "current_predicate(user:main/0) -> true ; "
    f"format(user_error, \"{NO_MAIN_MARKER}. "
    "Define main/0, for example: main :- write(hello), nl.~n\", []), "
    f"halt({NO_MAIN_EXIT_CODE})"
)


def image_name():
    return os.environ.get("MPLAB_PROLOG_IMAGE", DEFAULT_IMAGE)


def uses_initialization_main(source):
    return bool(_INIT_MAIN.search(source))


def swipl_args(source):
    """The swipl command line run inside the container."""
    args = [
        "swipl",
        "--on-error=status",  # an error printed while loading makes the exit code 1
        "-f", "none",         # no user init file
        "-q",
    ]
    if not uses_initialization_main(source):
        args += ["-g", _ENTRY_CHECK, "-g", "main"]
    args += ["-t", "halt", CONTAINER_SOURCE_PATH]
    return args


def container_user():
    uid = os.getuid() if hasattr(os, "getuid") else 65534
    gid = os.getgid() if hasattr(os, "getgid") else 65534
    if uid == 0:  # never run submitted code as root
        uid = gid = 65534
    return f"{uid}:{gid}"


def docker_command(name, workdir, source):
    return [
        "docker", "run", "--rm", "-i",
        "--pull=never",
        "--name", name,
        "--network", "none",
        f"--memory={MEMORY_LIMIT}",
        f"--memory-swap={MEMORY_LIMIT}",
        "--cpus=1",
        "--pids-limit=64",
        "--read-only",
        "--tmpfs", "/tmp:rw,nosuid,nodev,size=16m",
        "--ulimit", "core=0",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user", container_user(),
        "-e", "HOME=/tmp",
        "-e", "LANG=C.UTF-8",
        "-v", f"{workdir}:/code:ro",
        "-w", "/code",
        image_name(),
        # --verbose makes `timeout` print "timeout: sending signal ..." to
        # stderr when the limit is hit, so the mapping can tell a real
        # timeout from a program that calls halt(124).
        "timeout", "--verbose", "--kill-after=1", str(RUN_LIMIT_S),
        *swipl_args(source),
    ]


def _collect(stream, chunks, state):
    """Keep at most OUTPUT_LIMIT_BYTES, but keep reading so the program
    never blocks on a full pipe."""
    kept = 0
    while True:
        try:
            chunk = stream.read(8192)
        except OSError:
            return
        if not chunk:
            return
        room = OUTPUT_LIMIT_BYTES - kept
        if room > 0:
            chunks.append(chunk[:room])
            kept += min(room, len(chunk))
        if len(chunk) > max(room, 0):
            state["truncated"] = True


def _feed(stream, data):
    try:
        stream.write(data)
    except OSError:  # program exited without reading all its input
        pass
    finally:
        try:
            stream.close()
        except OSError:
            pass


def _remove_container(name):
    try:
        subprocess.run(
            ["docker", "rm", "-f", name],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        pass


def _kill_group(proc):
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass


def run_prolog(source, stdin_bytes):
    """Run one program. Always returns a RunResult, never raises."""
    workdir = None
    name = f"mplab-prolog-{uuid.uuid4().hex[:12]}"
    try:
        workdir = tempfile.mkdtemp(prefix="mplab-prolog-")
        os.chmod(workdir, 0o755)
        path = os.path.join(workdir, "main.pl")
        with open(path, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(source)
        os.chmod(path, 0o644)
        return _run(docker_command(name, workdir, source), name, stdin_bytes)
    except FileNotFoundError:
        return RunResult(exit_code=None, infra_error="Docker is not installed or not on PATH")
    except OSError as exc:
        return RunResult(exit_code=None, infra_error=f"Could not start the Prolog sandbox: {exc}")
    finally:
        if workdir is not None:
            shutil.rmtree(workdir, ignore_errors=True)


def _run(command, name, stdin_bytes):
    proc = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        start_new_session=True,
    )
    out_chunks, err_chunks = [], []
    out_state, err_state = {"truncated": False}, {"truncated": False}
    threads = [
        threading.Thread(target=_collect, args=(proc.stdout, out_chunks, out_state), daemon=True),
        threading.Thread(target=_collect, args=(proc.stderr, err_chunks, err_state), daemon=True),
        threading.Thread(target=_feed, args=(proc.stdin, stdin_bytes), daemon=True),
    ]
    started = time.monotonic()
    for thread in threads:
        thread.start()
    timed_out = False
    try:
        proc.wait(timeout=RUN_LIMIT_S + HOST_GRACE_S)
    except subprocess.TimeoutExpired:
        # Backstop: the in-container `timeout` should have fired already.
        timed_out = True
        _remove_container(name)
        _kill_group(proc)
        proc.wait()
    elapsed_ms = int((time.monotonic() - started) * 1000)
    for thread in threads:
        thread.join(timeout=2)
    for stream in (proc.stdout, proc.stderr):
        stream.close()
    code = None if timed_out else proc.returncode
    if code is not None and code < 0:
        # The docker client itself was killed by a signal, so --rm may not
        # have run. Remove the container to be safe.
        _remove_container(name)
        code = 128 - code
    return RunResult(
        exit_code=code,
        stdout=b"".join(out_chunks),
        stderr=b"".join(err_chunks),
        elapsed_ms=elapsed_ms,
        timed_out=timed_out,
        stdout_truncated=out_state["truncated"],
        stderr_truncated=err_state["truncated"],
    )
