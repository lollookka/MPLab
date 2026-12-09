"""MPLab shared execution runner: every language module uses it.

Each languages/<lang>/execute is the same launcher:
    exec python3 "$(dirname "$0")/../executor.py" <lang>
It reads ONE JSON request ``{language, source_code, stdin}`` from stdin, checks
or compiles the source and runs it in throwaway official Docker images (the
LANGS table below), and writes exactly ONE JSON response ``{status, stdout,
stderr, exit_code, execution_time_ms}`` (API_SPEC §2/§3) to stdout, then exits
0. The runner's own diagnostics go to stderr, never to stdout.

Install: docker pull every image in LANGS. Test: python3 tests/test_executor.py
and python3 tests/smoke_all_languages.py. Java files are named after the first
public class; Prolog programs must define main/0; Go compiles share a host
build cache so only the first build after a reboot is slow (~9 s).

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

Sandbox: each request uses one temp directory (prefix ``mplab-<lang>-``,
removed afterwards) and two isolated containers named
``mplab-<lang>-compile-<hex>`` (``/code`` mounted read-write, 10 s limit) and
``mplab-<lang>-run-<hex>`` (``/code`` mounted read-only, 5 s limit), with
``--network none``, ``--memory=256m --memory-swap=256m``, ``--cpus=1``,
``--pids-limit=64``, ``--read-only``, ``--tmpfs /tmp``, ``--cap-drop=ALL``,
``--security-opt=no-new-privileges``, and ``--user uid:gid``. On a host-side
timeout, ``docker kill`` terminates the container. Python 3 stdlib only.
"""

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import uuid

DOCKER_IMAGE = "gcc:13"
# One row per language, used by every module's `execute` launcher. Official
# Docker Hub images only. Columns: image, source file, compile/check step
# (None = no check), run step, extra env. "{main}" is the Java public class.
JVM = ["-XX:+UseSerialGC", "-XX:TieredStopAtLevel=1", "-Xshare:off"]
LANGS = {
    "c": ("gcc:13", "main.c", ["gcc", "main.c", "-o", "prog", "-lm"], ["./prog"], []),
    "cpp": (DOCKER_IMAGE, "main.cpp", ["g++", "main.cpp", "-o", "prog"], ["./prog"], []),
    "java": (
        "eclipse-temurin:21-jdk", "{main}.java",
        ["javac", *("-J" + f for f in JVM), "-d", ".", "{main}.java"],
        ["java", *JVM, "-cp", ".", "{main}"],
        ["HOME=/tmp"],
    ),
    "python": ("python:3.13-slim", "main.py", ["python", "-m", "py_compile", "main.py"],
               ["python", "-I", "main.py"], ["PYTHONDONTWRITEBYTECODE=1"]),
    "javascript": ("node:22-alpine", "main.js", ["node", "--check", "main.js"], ["node", "main.js"], []),
    "go": (
        "golang:1.23-alpine", "main.go",
        ["go", "build", "-o", "prog", "main.go"], ["./prog"],
        ["GOCACHE=/tmp/gocache", "GOPATH=/tmp/go", "HOME=/tmp", "CGO_ENABLED=0", "GOTOOLCHAIN=local"],
    ),
    "ruby": ("ruby:3.4-slim", "main.rb", ["ruby", "-c", "main.rb"], ["ruby", "main.rb"], []),
    "php": ("php:8.3-cli-alpine", "main.php", ["php", "-d", "display_errors=stderr", "-l", "main.php"],
            ["php", "-d", "display_errors=stderr", "main.php"], []),
    "haskell": ("haskell:9.6.7-slim-bullseye", "main.hs", ["ghc", "-O0", "-o", "prog", "main.hs"],
                ["./prog"], ["HOME=/tmp"]),
    # shortcut: the check only parses terms, so programs that declare op/3 operators may fail it; switch to a load check if that bites.
    "prolog": (
        "swipl:stable", "main.pl",
        ["swipl", "-q", "-g",
         "open('main.pl',read,S),repeat,read_term(S,T,[]),T==end_of_file,!,halt", "-t", "halt(1)"],
        ["swipl", "-q", "-g", "main", "-t", "halt", "main.pl"],
        ["HOME=/tmp"],
    ),
}
JAVA_PUBLIC_CLASS = re.compile(r"\bpublic\s+(?:(?:final|abstract)\s+)*class\s+([A-Za-z_$][\w$]*)")


def _spec(lang, source):
    """The LANGS row with {main} filled in (Java needs the file named after its public class)."""
    m = JAVA_PUBLIC_CLASS.search(source) if lang == "java" else None
    main_name = m.group(1) if m else "Main"
    fill = lambda v: v.replace("{main}", main_name) if isinstance(v, str) else v
    image, filename, compile_cmd, run_cmd, env = LANGS[lang]
    return (image, fill(filename), compile_cmd and [fill(a) for a in compile_cmd],
            [fill(a) for a in run_cmd], env)
OUTPUT_LIMIT_BYTES = 64 * 1024
COMPILE_LIMIT_S = 10
RUN_LIMIT_S = 5
HOST_TIMEOUT_GRACE_S = 5.0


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


WSL_DOCKER_STUB_PREFIX = "The command 'docker' could not be found in this WSL 2 distro."


def _is_wsl_docker_stub(code, out_text, err_text):
    return code == 1 and not err_text and out_text.startswith(WSL_DOCKER_STUB_PREFIX)


def _docker_cmd(name, workdir, writable, limit_s, inner_cmd, image=DOCKER_IMAGE, env=(), mounts=()):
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
        "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
        "--ulimit", "core=0",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-v", mount,
        *[a for m in mounts for a in ("-v", m)],
        "-w", "/code",
        *[a for e in env for a in ("-e", e)],
        image,
        "timeout", "-k", "1", str(limit_s),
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


def _compile_mounts(lang):
    """Go rebuilds the standard library from scratch (~9 s) without a cache, so
    compiles share one host build cache. Only the Go toolchain writes it: a
    compile never runs user code (no cgo, no go:generate in `go build`)."""
    if lang != "go":
        return []
    cache = os.path.join(tempfile.gettempdir(), f"mplab-go-cache-{os.getuid()}")
    os.makedirs(cache, mode=0o700, exist_ok=True)
    return [f"{cache}:/tmp/gocache"]


def _compile(workdir, lang="cpp", spec=None):
    """Compile/check the source inside Docker. Returns None on success, else response."""
    image, _, compile_cmd, _, env = spec or LANGS[lang]
    if compile_cmd is None:
        return None
    name = f"mplab-{lang}-compile-{uuid.uuid4().hex[:12]}"
    cmd = _docker_cmd(name, workdir, True, COMPILE_LIMIT_S, compile_cmd, image, env, _compile_mounts(lang))
    timed_out, code, out, err, _ = _run_container(
        name, cmd, None, COMPILE_LIMIT_S + HOST_TIMEOUT_GRACE_S
    )
    if not timed_out and code == 0:
        return None
    out_text, err_text = _clip(out or b""), _clip(err or b"")
    if code == 125 or (code is not None and code < 0) or _is_wsl_docker_stub(code, out_text, err_text):
        return _internal_error(
            err_text or out_text or f"MPLab {lang} module: docker failed to start compile container"
        )
    if timed_out or code == 124:
        return _response(
            "compile_error",
            stderr=err_text or f"compilation timed out after {COMPILE_LIMIT_S} seconds",
        )
    return _response(
        "compile_error",
        stderr=err_text or out_text or f"compilation failed (exit code {code})",
    )


def _run(workdir, stdin_data, lang="cpp", spec=None):
    """Run the program inside Docker with /code mounted read-only."""
    image, _, _, run_cmd, env = spec or LANGS[lang]
    name = f"mplab-{lang}-run-{uuid.uuid4().hex[:12]}"
    cmd = _docker_cmd(name, workdir, False, RUN_LIMIT_S, run_cmd, image, env)
    timed_out, code, out, err, elapsed_ms = _run_container(
        name, cmd, stdin_data.encode("utf-8"), RUN_LIMIT_S + HOST_TIMEOUT_GRACE_S
    )
    out_text, err_text = _clip(out or b""), _clip(err or b"")
    if timed_out or code == 124:
        return _response("timeout", out_text, err_text, None, RUN_LIMIT_S * 1000)
    if (
        code == 125
        and ("docker:" in err_text.lower() or "cannot connect to the docker daemon" in err_text.lower())
    ) or (code is not None and code < 0):
        return _internal_error(err_text or f"MPLab {lang} module: docker failed to run container")
    if code == 0:
        return _response("success", out_text, err_text, 0, elapsed_ms)
    if code > 128:
        try:
            sig_name = signal.Signals(code - 128).name
            err_text = (err_text + "\n" if err_text else "") + "killed by signal %s" % sig_name
        except ValueError:
            pass
    return _response("runtime_error", out_text, err_text, code, elapsed_ms)


def execute(request, lang="cpp"):
    if (
        not isinstance(request, dict)
        or not isinstance(request.get("language"), str)
        or not isinstance(request.get("source_code"), str)
        or not isinstance(request.get("stdin", ""), str)
    ):
        return _internal_error(f"MPLab {lang} module: malformed request envelope")
    if request["language"] != lang or lang not in LANGS:
        return _response("unsupported_language")

    workdir = tempfile.mkdtemp(prefix=f"mplab-{lang}-")
    try:
        spec = _spec(lang, request["source_code"])
        with open(os.path.join(workdir, spec[1]), "wb") as f:
            f.write(request["source_code"].encode("utf-8"))
        err_resp = _compile(workdir, lang, spec)
        if err_resp is not None:
            return err_resp
        return _run(workdir, request.get("stdin", ""), lang, spec)
    except FileNotFoundError:
        return _internal_error(f"MPLab {lang} module: docker not found")
    finally:
        shutil.rmtree(workdir, ignore_errors=True)


def main(lang="cpp"):
    try:
        request = json.loads(sys.stdin.buffer.read())
    except Exception:
        request = None
    try:
        response = execute(request, lang)
    except Exception as exc:  # never leak a traceback into a response
        response = _internal_error("MPLab %s module: %s" % (lang, exc))
    sys.stdout.buffer.write((json.dumps(response) + "\n").encode("utf-8"))
    sys.stdout.buffer.flush()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "cpp")
