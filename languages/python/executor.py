"""Handle controller input and execute Python inside the local Docker sandbox."""
import json
import sys
import time
from dataclasses import dataclass

from sandbox import SandboxError, check_engine, run_stage

REQUEST_LIMIT = 2 * 1024 * 1024
COMPILE_SECONDS = 10
RUN_SECONDS = 5
REQUEST_SECONDS = 27


@dataclass(frozen=True)
class ExecutionResult:
    phase: str
    stdout: bytes = b""
    stderr: bytes = b""
    exit_code: int | None = None
    execution_time_ms: int | None = None
    timed_out: bool = False
    oom_killed: bool = False
    output_truncated: bool = False


def run_request(request):
    """Return raw execution facts for result_handler.format_result."""
    if not isinstance(request, dict) or any(
        not isinstance(request.get(key), str) for key in ("language", "source_code", "stdin")
    ):
        return ExecutionResult("internal_error", stderr=b"Invalid execution request.")
    if request["language"] != "python":
        return ExecutionResult("unsupported_language", stderr=b"Unsupported language.")

    try:
        source = request["source_code"].encode("utf-8")
        data = request["stdin"].encode("utf-8")
    except UnicodeError:
        return ExecutionResult("internal_error", stderr=b"Source and input must be valid UTF-8.")
    if len(source) > REQUEST_LIMIT or len(data) > REQUEST_LIMIT:
        return ExecutionResult("internal_error", stderr=b"Source or input exceeds the module limit.")

    try:
        deadline = time.monotonic() + REQUEST_SECONDS
        check_engine(deadline)
        compiled = run_stage("compile", source, COMPILE_SECONDS, deadline)
        if compiled.exit_code != 0 or compiled.timed_out or compiled.oom_killed:
            return ExecutionResult(
                "compile", compiled.stdout, compiled.stderr, compiled.exit_code,
                timed_out=compiled.timed_out, oom_killed=compiled.oom_killed,
                output_truncated=compiled.output_truncated,
            )

        payload = len(source).to_bytes(4, "big") + source + data
        ran = run_stage("run", payload, RUN_SECONDS, deadline)
        return ExecutionResult(
            "run", ran.stdout, ran.stderr, ran.exit_code, ran.execution_time_ms,
            timed_out=ran.timed_out, oom_killed=ran.oom_killed,
            output_truncated=ran.output_truncated,
        )
    except SandboxError as error:
        print(f"MPLab Python sandbox: {error}", file=sys.stderr)
        return ExecutionResult("internal_error", stderr=b"Python sandbox unavailable.")


def main():
    try:
        from result_handler import format_result
    except ImportError:
        print("MPLab Python: result_handler.format_result is unavailable.", file=sys.stderr)
        response = {
            "status": "internal_error", "stdout": "", "stderr": "Python result handler unavailable.",
            "exit_code": None, "execution_time_ms": None,
        }
    else:
        try:
            raw = sys.stdin.buffer.read(REQUEST_LIMIT + 1)
            if len(raw) > REQUEST_LIMIT:
                raise ValueError("Request exceeds the module limit.")
            request = json.loads(raw)
        except (ValueError, RecursionError):
            request = None
        response = format_result(run_request(request))
    print(json.dumps(response, ensure_ascii=True))


if __name__ == "__main__":
    main()
