"""Group 2 execution-controller client for automated assessment."""

from __future__ import annotations

import json
import math
import os
import time
import urllib.error
import urllib.request
from typing import Any

DEFAULT_CONTROLLER_URL = "http://127.0.0.1:8000"
DEFAULT_EXECUTE_TIMEOUT_SECONDS = 65.0
DEFAULT_RETRY_DELAY_SECONDS = 0.5

# Backwards-compatible module constants; functions still read the environment
# at call time so tests and processes can change configuration dynamically.
MPLAB_CONTROLLER_URL = DEFAULT_CONTROLLER_URL
MPLAB_EXECUTE_TIMEOUT_SECONDS = DEFAULT_EXECUTE_TIMEOUT_SECONDS

__all__ = [
    "ExecuteClientError",
    "ControllerBusyError",
    "execute_code",
]


class ExecuteClientError(RuntimeError):
    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        stderr: str | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.stderr = stderr


class ControllerBusyError(ExecuteClientError):
    pass


def get_controller_url() -> str:
    configured = os.environ.get("MPLAB_CONTROLLER_URL")
    if configured is None:
        configured = MPLAB_CONTROLLER_URL
    return configured.rstrip("/")


def get_execute_timeout() -> float:
    configured = os.environ.get("MPLAB_EXECUTE_TIMEOUT_SECONDS")
    value: Any = configured if configured is not None else MPLAB_EXECUTE_TIMEOUT_SECONDS
    try:
        timeout = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("MPLAB_EXECUTE_TIMEOUT_SECONDS must be a number >= 65") from exc
    if not math.isfinite(timeout) or timeout < 65.0:
        raise ValueError("MPLAB_EXECUTE_TIMEOUT_SECONDS must be >= 65")
    return timeout


def get_retry_delay() -> float:
    configured = os.environ.get("MPLAB_EXECUTE_RETRY_DELAY_SECONDS")
    if configured is None:
        return DEFAULT_RETRY_DELAY_SECONDS
    try:
        return max(0.0, float(configured))
    except (TypeError, ValueError) as exc:
        raise ValueError("MPLAB_EXECUTE_RETRY_DELAY_SECONDS must be a number") from exc


def _decode_http_error(error: urllib.error.HTTPError) -> tuple[int, str]:
    status_code = error.code
    try:
        raw = error.read()
    except Exception:
        raw = b""
    try:
        text = raw.decode("utf-8", errors="replace").strip()
    except Exception:
        text = ""
    if not text:
        text = str(error.reason)

    try:
        parsed = json.loads(text)
    except (json.JSONDecodeError, TypeError):
        parsed = None
    if isinstance(parsed, dict) and isinstance(parsed.get("stderr"), str):
        return status_code, parsed["stderr"]
    return status_code, text


def _parse_success(raw: bytes) -> dict[str, Any]:
    try:
        parsed = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ExecuteClientError("Controller returned invalid JSON") from exc
    if not isinstance(parsed, dict):
        raise ExecuteClientError("Controller returned invalid JSON: expected an object")
    if "status" not in parsed or "stdout" not in parsed or "stderr" not in parsed:
        raise ExecuteClientError("Controller response missing required fields")
    return parsed


def execute_code(
    language: str,
    source_code: str,
    stdin: str | None = "",
) -> dict[str, Any]:
    url = get_controller_url()
    timeout = get_execute_timeout()
    body = json.dumps(
        {
            "language": language,
            "source_code": source_code,
            "stdin": "" if stdin is None else stdin,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        f"{url}/api/execute",
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    last_busy_stderr: str | None = None
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                status_code = response.getcode()
                if status_code != 200:
                    raise ExecuteClientError(
                        f"Controller returned HTTP {status_code}",
                        status_code=status_code,
                    )
                return _parse_success(response.read())
        except urllib.error.HTTPError as exc:
            status_code, stderr = _decode_http_error(exc)
            if status_code == 503:
                if stderr and stderr != str(exc.reason):
                    last_busy_stderr = stderr
                if attempt == 0:
                    time.sleep(get_retry_delay())
                    continue
                busy_stderr = (
                    last_busy_stderr
                    if stderr == str(exc.reason)
                    else stderr or last_busy_stderr
                )
                raise ControllerBusyError(
                    busy_stderr or "MPLab is busy, try again.",
                    status_code=503,
                    stderr=busy_stderr,
                )
            raise ExecuteClientError(
                stderr or f"Controller returned HTTP {status_code}",
                status_code=status_code,
                stderr=stderr,
            )
        except urllib.error.URLError as exc:
            reason = getattr(exc, "reason", exc)
            raise ExecuteClientError(f"Could not reach execution controller: {reason}") from exc
        except TimeoutError as exc:
            raise ExecuteClientError("Execution controller request timed out") from exc
        except ExecuteClientError:
            raise

