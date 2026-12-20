"""Group 4 grading-data client for automated assessment."""

from __future__ import annotations

import json
import math
import os
import urllib.error
import urllib.request
from typing import Any

from services.assessment.validation import validate_max_mark

DEFAULT_LECTURER_URL = "http://127.0.0.1:8002"
DEFAULT_MAX_MARK = "10"
DEFAULT_GRADING_TIMEOUT_SECONDS = 15.0

__all__ = [
    "GradingClientError",
    "GradingNotFoundError",
    "fetch_grading",
]


class GradingClientError(RuntimeError):
    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class GradingNotFoundError(GradingClientError):
    def __init__(self, question_id: int) -> None:
        super().__init__(
            f"Question {question_id} not found",
            status_code=404,
        )
        self.question_id = question_id


def _get_lecturer_url() -> str:
    return os.environ.get("MPLAB_LECTURER_URL", DEFAULT_LECTURER_URL).rstrip("/")


def _get_grading_timeout() -> float:
    configured = os.environ.get("MPLAB_GRADING_TIMEOUT_SECONDS")
    if configured is None:
        return DEFAULT_GRADING_TIMEOUT_SECONDS
    try:
        timeout = float(configured)
    except (TypeError, ValueError) as exc:
        raise ValueError("MPLAB_GRADING_TIMEOUT_SECONDS must be a number") from exc
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("MPLAB_GRADING_TIMEOUT_SECONDS must be positive")
    return timeout


def _get_default_max_mark() -> int:
    configured = os.environ.get("MPLAB_DEFAULT_MAX_MARK", DEFAULT_MAX_MARK)
    if not isinstance(configured, str) or not configured.isdigit():
        raise ValueError("MPLAB_DEFAULT_MAX_MARK must be a positive integer")
    try:
        return validate_max_mark(int(configured))
    except (TypeError, ValueError) as exc:
        raise ValueError("MPLAB_DEFAULT_MAX_MARK must be a positive integer") from exc


def _normalize_grading(
    raw: dict[str, Any],
    *,
    requested_question_id: int,
) -> dict[str, Any]:
    question_id = raw.get("question_id")
    if question_id is None:
        question_id = raw.get("id", requested_question_id)

    test_cases = raw.get("test_cases")
    if test_cases is None:
        test_cases = []
    elif isinstance(test_cases, list):
        test_cases = [
            dict(case) if isinstance(case, dict) else case
            for case in test_cases
        ]

    if "max_mark" not in raw or raw["max_mark"] is None:
        max_mark = _get_default_max_mark()
    else:
        max_mark = raw["max_mark"]

    return {
        "question_id": question_id,
        "language": raw.get("language"),
        "max_mark": max_mark,
        "test_cases": test_cases,
    }


def fetch_grading(question_id: int) -> dict[str, Any]:
    mode = os.environ.get("MPLAB_GRADING_MODE", "http").strip().lower()
    if mode not in ("http", "storage"):
        raise ValueError('MPLAB_GRADING_MODE must be "http" or "storage"')

    if mode == "storage":
        try:
            from services.lecturer.question_storage import (
                QuestionNotFoundError,
                QuestionStorage,
            )

            storage = QuestionStorage()
            try:
                raw = storage.get_question(
                    question_id,
                    include_test_cases=True,
                    include_hidden=True,
                )
            except QuestionNotFoundError as exc:
                raise GradingNotFoundError(question_id) from exc
            return _normalize_grading(raw, requested_question_id=question_id)
        except GradingNotFoundError:
            raise
        except ImportError as exc:
            raise GradingClientError("Lecturer storage module is unavailable") from exc
        except Exception as exc:
            if isinstance(exc, GradingClientError):
                raise
            raise GradingClientError(f"Lecturer storage error: {exc}") from exc

    url = f"{_get_lecturer_url()}/api/questions/{question_id}/grading"
    request = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=_get_grading_timeout()) as response:
            try:
                raw = json.loads(response.read().decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise GradingClientError("Lecturer returned invalid JSON") from exc
            if not isinstance(raw, dict):
                raise GradingClientError("Lecturer response must be a JSON object")
            return _normalize_grading(raw, requested_question_id=question_id)
    except urllib.error.HTTPError as exc:
        status_code = exc.code
        if status_code == 404:
            raise GradingNotFoundError(question_id) from exc
        raise GradingClientError(
            f"Lecturer returned HTTP {status_code}",
            status_code=status_code,
        ) from exc
    except urllib.error.URLError as exc:
        raise GradingClientError(f"Could not reach lecturer service: {exc.reason}") from exc
    except TimeoutError as exc:
        raise GradingClientError("Lecturer service request timed out") from exc
    except GradingClientError:
        raise
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise GradingClientError("Lecturer returned invalid JSON") from exc

