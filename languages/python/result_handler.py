
"""Format raw Python executor results as the MPLab API response."""

from typing import Any
import math


RUN_TIME_LIMIT_MS = 5000


def _decode_stream(value: Any) -> str:
    """Decode captured output safely, including invalid UTF-8 bytes."""
    if value is None:
        return ""

    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")

    if isinstance(value, str):
        return value

    return ""


def _get(result: Any, field: str, default: Any = None) -> Any:
    """Read a field from either the executor dataclass or a dictionary."""
    if isinstance(result, dict):
        return result.get(field, default)

    return getattr(result, field, default)


def _valid_number(value: Any) -> bool:
    """Check whether an execution time is a valid non-negative number."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def format_result(result: Any) -> dict:
    """Convert an ExecutionResult into the five-field MPLab response."""

    phase = _get(result, "phase")

    stdout = _decode_stream(_get(result, "stdout", b""))
    stderr = _decode_stream(_get(result, "stderr", b""))

    exit_code = _get(result, "exit_code")
    execution_time_ms = _get(result, "execution_time_ms")

    timed_out = bool(_get(result, "timed_out", False))
    oom_killed = bool(_get(result, "oom_killed", False))

    status = "internal_error"
    response_exit_code = None
    response_time_ms = None

    # Handle unsupported languages and internal failures.
    if phase == "unsupported_language":
        status = "unsupported_language"

    elif phase == "internal_error":
        status = "internal_error"

    # Syntax checking failed before the program could run.
    elif phase == "compile":
        status = "compile_error"

        if not stderr:
            if timed_out:
                stderr = (
                    "Python syntax checking exceeded "
                    "the 10-second compile limit."
                )
            elif oom_killed:
                stderr = (
                    "Python syntax checking was terminated "
                    "because the memory limit was exceeded."
                )
            else:
                stderr = "Python syntax checking failed."

    # Handle the actual execution stage.
    elif phase == "run":

        # Program exceeded the 5-second execution limit.
        if timed_out:
            status = "timeout"
            response_time_ms = RUN_TIME_LIMIT_MS

            if not stderr:
                stderr = "Python execution exceeded the 5-second time limit."

        # Docker terminated the program because of memory usage.
        elif oom_killed:
            if (
                not isinstance(exit_code, int)
                or isinstance(exit_code, bool)
                or not _valid_number(execution_time_ms)
            ):
                status = "internal_error"
                stderr = stderr or (
                    "Python memory-limit termination did not return "
                    "valid execution details."
                )
            else:
                status = "runtime_error"
                response_exit_code = exit_code
                response_time_ms = execution_time_ms

                if not stderr:
                    stderr = (
                        "Python execution was terminated because "
                        "the memory limit was exceeded."
                    )

        # Check the actual program exit code.
        elif isinstance(exit_code, int) and not isinstance(exit_code, bool):

            if not _valid_number(execution_time_ms):
                status = "internal_error"
                stderr = stderr or (
                    "Python execution did not return a valid execution time."
                )

            elif exit_code == 0:
                status = "success"
                response_exit_code = 0
                response_time_ms = execution_time_ms

            else:
                status = "runtime_error"
                response_exit_code = exit_code
                response_time_ms = execution_time_ms

                if not stderr:
                    stderr = (
                        f"Python program exited with status code {exit_code}."
                    )

        else:
            status = "internal_error"
            stderr = stderr or (
                "Python execution did not return a valid exit code."
            )

    else:
        status = "internal_error"
        stderr = stderr or (
            "Python executor returned an unknown result phase."
        )

    # Enforce the API field requirements.
    if status in {
        "compile_error",
        "unsupported_language",
        "internal_error",
    }:
        response_exit_code = None
        response_time_ms = None

    elif status == "timeout":
        response_exit_code = None
        response_time_ms = RUN_TIME_LIMIT_MS

    # Return exactly the five fields required by MPLab API v1.1.
    return {
        "status": status,
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": response_exit_code,
        "execution_time_ms": response_time_ms,
    }
