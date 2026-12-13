"""Shared helpers for the Group 9 Haskell Task E test suites.

Python 3 standard library only, like the rest of the module.

Sandbox selection for the tests that run real Haskell code:

* ``MPLAB_HASKELL_SANDBOX=docker`` or ``local`` forces a mode.
* Otherwise Docker is used when the daemon is reachable and the sandbox image
  is present, then local GHC, otherwise those tests are skipped.
"""

import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
HASKELL_DIR = os.path.abspath(os.path.join(HERE, ".."))
REPO_ROOT = os.path.abspath(os.path.join(HASKELL_DIR, "..", ".."))
LAUNCHER = os.path.join(HASKELL_DIR, "execute")
EXAMPLES_DIR = os.path.join(HASKELL_DIR, "examples")
RESPONSE_FIELDS = {"status", "stdout", "stderr", "exit_code", "execution_time_ms"}
STATUSES = {
    "success", "compile_error", "runtime_error",
    "timeout", "unsupported_language", "internal_error",
}
OUTPUT_LIMIT_BYTES = 64 * 1024

if HASKELL_DIR not in sys.path:
    sys.path.insert(0, HASKELL_DIR)
import executor  # noqa: E402


def _docker_ready():
    if not shutil.which("docker"):
        return False
    try:
        result = subprocess.run(
            ["docker", "image", "inspect", executor.DOCKER_IMAGE],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=20,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def detect_sandbox():
    """Return 'docker', 'local' or None when no Haskell toolchain is usable."""
    forced = os.environ.get("MPLAB_HASKELL_SANDBOX", "").strip().lower()
    if forced == "docker":
        return "docker" if _docker_ready() else None
    if forced == "local":
        return "local" if shutil.which("ghc") else None
    if _docker_ready():
        return "docker"
    if shutil.which("ghc"):
        return "local"
    return None


SANDBOX = detect_sandbox()
SKIP_REASON = (
    "No Haskell toolchain: pull/build the Docker image "
    f"{executor.DOCKER_IMAGE} or install ghc and set MPLAB_HASKELL_SANDBOX=local"
)


def module_env():
    return {**os.environ, "MPLAB_HASKELL_SANDBOX": SANDBOX or "docker"}


def run_launcher(request=None, raw=None, timeout=40):
    """Run languages/haskell/execute exactly the way the controller does."""
    payload = raw if raw is not None else json.dumps(request).encode("utf-8")
    return subprocess.run(
        [LAUNCHER],
        input=payload,
        cwd=REPO_ROOT,
        capture_output=True,
        timeout=timeout,
        env=module_env(),
        check=False,
    )


def haskell_request(source, stdin=""):
    return {"language": "haskell", "source_code": source, "stdin": stdin}


def spec_violation(body):
    """Return None if body follows API_SPEC sections 2 and 3, else a reason."""
    if not isinstance(body, dict):
        return f"expected a JSON object, got {type(body).__name__}"
    if set(body) != RESPONSE_FIELDS:
        return f"fields are {sorted(body)}, expected {sorted(RESPONSE_FIELDS)}"
    status = body["status"]
    if status not in STATUSES:
        return f"unknown status {status!r}"
    if not isinstance(body["stdout"], str) or not isinstance(body["stderr"], str):
        return "stdout and stderr must be strings"
    if len(body["stdout"].encode("utf-8")) > OUTPUT_LIMIT_BYTES:
        return "stdout is over the 64 KB limit"
    if len(body["stderr"].encode("utf-8")) > OUTPUT_LIMIT_BYTES:
        return "stderr is over the 64 KB limit"
    code, ms = body["exit_code"], body["execution_time_ms"]
    is_int = isinstance(code, int) and not isinstance(code, bool)
    is_num = isinstance(ms, (int, float)) and not isinstance(ms, bool)
    if status == "success" and (code != 0 or not is_num):
        return f"success needs exit_code 0 and a time (got {code}, {ms})"
    if status == "runtime_error" and (not is_int or code == 0 or not is_num):
        return f"runtime_error needs a non-zero exit_code and a time (got {code}, {ms})"
    if status == "timeout" and (code is not None or not is_num):
        return f"timeout needs exit_code null and a time (got {code}, {ms})"
    if status in ("compile_error", "unsupported_language", "internal_error") and (
        code is not None or ms is not None
    ):
        return f"{status} needs null exit_code and execution_time_ms (got {code}, {ms})"
    return None


def leftover_containers():
    """Names of mplab-haskell containers still present (Docker mode only)."""
    if SANDBOX != "docker":
        return []
    result = subprocess.run(
        ["docker", "ps", "-a", "--filter", "name=mplab-haskell-", "--format", "{{.Names}}"],
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    return [line for line in result.stdout.splitlines() if line.strip()]


# ---------------------------------------------------------------- controller


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def find_controller():
    """Path of a built mplab-controller binary, building it with cargo if needed."""
    override = os.environ.get("MPLAB_CONTROLLER_BIN")
    if override:
        return override if os.access(override, os.X_OK) else None
    for profile in ("release", "debug"):
        path = os.path.join(REPO_ROOT, "controller", "target", profile, "mplab-controller")
        if os.access(path, os.X_OK):
            return path
    if shutil.which("cargo"):
        subprocess.run(
            ["cargo", "build", "--release", "--locked",
             "--manifest-path", os.path.join(REPO_ROOT, "controller", "Cargo.toml")],
            check=False,
        )
        path = os.path.join(REPO_ROOT, "controller", "target", "release", "mplab-controller")
        if os.access(path, os.X_OK):
            return path
    return None


class Controller:
    """Start Group 2's controller from the repo root on a free port."""

    def __init__(self, binary):
        self.binary = binary
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        self.proc = None
        self.log_path = None

    def start(self):
        env = {**module_env(), "MPLAB_PORT": str(self.port), "MPLAB_ROOT": REPO_ROOT}
        self.log_path = os.path.join(
            os.environ.get("TMPDIR", "/tmp"), f"mplab-controller-{self.port}.log"
        )
        log = open(self.log_path, "wb")
        self.proc = subprocess.Popen(
            [self.binary], cwd=REPO_ROOT, env=env,
            stdout=subprocess.DEVNULL, stderr=log,
        )
        log.close()
        deadline = time.monotonic() + 20
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                raise RuntimeError(f"controller exited early, see {self.log_path}")
            try:
                with socket.create_connection(("127.0.0.1", self.port), timeout=0.5):
                    return self
            except OSError:
                time.sleep(0.2)
        self.stop()
        raise RuntimeError("controller did not start listening within 20 s")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=5)

    def call(self, path, body=None, raw=None, method=None, timeout=65):
        """Return (http_status, parsed_json_or_None)."""
        data = raw if raw is not None else (
            json.dumps(body).encode("utf-8") if body is not None else None
        )
        request = urllib.request.Request(
            self.base + path,
            data=data,
            method=method or ("POST" if data is not None else "GET"),
            headers={"Content-Type": "application/json"} if data is not None else {},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                code, payload = response.status, response.read()
        except urllib.error.HTTPError as err:
            with err:
                code, payload = err.code, err.read()
        try:
            parsed = json.loads(payload.decode("utf-8")) if payload else None
        except ValueError:
            parsed = None
        return code, parsed

    def execute(self, source, stdin="", language="haskell"):
        return self.call(
            "/api/execute",
            {"language": language, "source_code": source, "stdin": stdin},
        )
