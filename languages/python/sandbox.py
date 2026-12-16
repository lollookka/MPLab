"""Bounded, disposable CPython containers for the local Docker environment."""
import json
import os
import selectors
import subprocess
import time
from dataclasses import dataclass
from uuid import uuid4

IMAGE = "mplab-cpython-task-c:3.13"
OUTPUT_LIMIT = 64 * 1024
MARKER = b"R"
DOCKER = os.getenv("MPLAB_DOCKER", "docker")
# The controller's backstop is 30 seconds. Reserve time to remove a stopped job.
STAGE_START_SECONDS = 2.5
COMMAND_SECONDS = 2
CHUNK = 8192


class SandboxError(RuntimeError):
    pass


@dataclass(frozen=True)
class StageResult:
    stdout: bytes
    stderr: bytes
    exit_code: int | None
    execution_time_ms: int
    timed_out: bool
    oom_killed: bool
    output_truncated: bool


def docker(*args, deadline=None):
    timeout = COMMAND_SECONDS if deadline is None else min(COMMAND_SECONDS, deadline - time.monotonic())
    if timeout <= 0:
        raise SandboxError("Module execution budget exhausted.")
    try:
        return subprocess.run(
            [DOCKER, *args], stdin=subprocess.DEVNULL, capture_output=True,
            timeout=timeout, check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError) as error:
        raise SandboxError(f"Docker {args[0]} did not complete successfully.") from error


def docker_json(*args, deadline):
    try:
        return json.loads(docker(*args, deadline=deadline))
    except ValueError as error:
        raise SandboxError(f"Docker {args[0]} returned invalid metadata.") from error


def check_engine(deadline):
    info = docker_json("info", "--format", "{{json .}}", deadline=deadline)
    if (
        info.get("OSType") != "linux"
        or info.get("CgroupVersion") != "2"
        or info.get("CgroupDriver") not in {"systemd", "cgroupfs"}
        or not all(info.get(key) for key in ("CpuCfsQuota", "MemoryLimit", "SwapLimit", "PidsLimit"))
    ):
        raise SandboxError("A Linux Docker engine with cgroup v2 CPU, memory, swap and PID limits is required.")


def run_stage(stage, payload, seconds, deadline):
    name = f"mplab-python-{uuid4().hex}"
    stage_deadline = deadline - COMMAND_SECONDS - 0.5
    created = False
    try:
        docker(
            "create", "--name", name, "--label", "edu.um.mplab.module=python-task-c",
            "--pull=never", "--interactive", "--init", "--network=none", "--ipc=none",
            "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
            "--cgroupns=private", "--user=65534:65534", "--cpus=0.5", "--memory=256m",
            "--memory-swap=256m", "--pids-limit=16", "--log-driver=none",
            "--ulimit", "core=0:0", "--ulimit", "fsize=4194304:4194304",
            "--tmpfs", "/work:rw,noexec,nosuid,nodev,size=8m,mode=1777",
            "--tmpfs", "/tmp:rw,noexec,nosuid,nodev,size=4m,mode=1777",
            "--workdir", "/work", IMAGE, stage, deadline=stage_deadline,
        )
        created = True
        stdout, stderr, elapsed_ms, timed_out, truncated = attach(name, payload, seconds, stage_deadline)
        if timed_out:
            return StageResult(stdout, stderr, None, seconds * 1000, True, False, truncated)

        state = docker_json("inspect", "--format", "{{json .State}}", name, deadline=stage_deadline)
        oom_killed = bool(state.get("OOMKilled"))
        if state.get("Running") or state.get("Error") or (elapsed_ms is None and not oom_killed):
            raise SandboxError(f"The sandbox did not complete its {stage} stage.")
        return StageResult(
            stdout, stderr, state["ExitCode"], elapsed_ms or 0, False, oom_killed, truncated,
        )
    finally:
        if created:
            docker("rm", "--force", name, deadline=deadline)
        else:
            # A timed-out create can have reached the daemon before the CLI returned.
            try:
                docker("rm", "--force", name, deadline=deadline)
            except SandboxError:
                pass


def attach(name, payload, seconds, stage_deadline):
    """Pump both pipes, discard excess output, and time only the marked phase."""
    stdout = bytearray()
    stderr = bytearray()
    offset = 0
    started = None
    timed_out = False
    truncated = False
    try:
        process = subprocess.Popen(
            [DOCKER, "start", "--attach", "--interactive", name],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=0,
        )
    except OSError as error:
        raise SandboxError("Cannot attach to the Docker container.") from error

    def close_stream(selector, stream):
        selector.unregister(stream)
        stream.close()

    deadline = time.monotonic() + STAGE_START_SECONDS
    try:
        with selectors.DefaultSelector() as selector:
            for stream in (process.stdin, process.stdout, process.stderr):
                os.set_blocking(stream.fileno(), False)
                event = selectors.EVENT_WRITE if stream is process.stdin else selectors.EVENT_READ
                selector.register(stream, event)

            while selector.get_map():
                remaining = min(deadline, stage_deadline) - time.monotonic()
                if remaining <= 0:
                    if stage_deadline < deadline:
                        raise SandboxError("Module execution budget exhausted.")
                    if started is None:
                        raise SandboxError("Sandbox worker did not signal that it started.")
                    timed_out = True
                    break

                for key, _ in selector.select(remaining):
                    stream = key.fileobj
                    if stream is process.stdin:
                        try:
                            if offset < len(payload):
                                offset += os.write(key.fd, payload[offset:offset + CHUNK])
                        except BrokenPipeError:
                            offset = len(payload)
                        except BlockingIOError:
                            continue
                        if offset == len(payload):
                            close_stream(selector, stream)
                        continue

                    try:
                        chunk = os.read(key.fd, CHUNK)
                    except BlockingIOError:
                        continue
                    if not chunk:
                        close_stream(selector, stream)
                        continue
                    if stream is process.stdout and started is None:
                        if chunk[:1] != MARKER:
                            raise SandboxError("Unexpected sandbox worker output before start.")
                        started = time.monotonic()
                        deadline = started + seconds
                        chunk = chunk[1:]
                    buffer = stdout if stream is process.stdout else stderr
                    capacity = OUTPUT_LIMIT - len(stdout) - len(stderr)
                    buffer.extend(chunk[:capacity])
                    truncated |= len(chunk) > capacity

        if not timed_out:
            try:
                process.wait(timeout=max(0, min(deadline, stage_deadline) - time.monotonic()))
            except subprocess.TimeoutExpired as error:
                if stage_deadline < deadline:
                    raise SandboxError("Module execution budget exhausted.") from error
                if started is None:
                    raise SandboxError("Sandbox worker did not finish starting.") from error
                timed_out = True
        elapsed_ms = None if started is None else min(seconds * 1000, round((time.monotonic() - started) * 1000))
        return bytes(stdout), bytes(stderr), elapsed_ms, timed_out, truncated
    except OSError as error:
        raise SandboxError("Failed to exchange data with the sandbox.") from error
    finally:
        if process.poll() is None:
            process.kill()
            try:
                process.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                pass
        for stream in (process.stdin, process.stdout, process.stderr):
            stream.close()
