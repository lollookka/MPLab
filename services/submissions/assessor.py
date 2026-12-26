"""Bridge between Group 6 submissions storage and Group 5 assessment.

Calls Group 5's ``services.assessment.assessor.assess_submission`` and stores
the returned result using ``SubmissionStore.save_assessment``.

Environment variables
---------------------
* ``MPLAB_ASSESS_MODE``: ``"live"`` (default) or ``"mock"``.
  - ``"live"`` fetches grading data from Group 4 via
    ``services.assessment.grading_client.fetch_grading`` and runs code via
    ``services.assessment.execute_client.execute_code`` (Group 2).
  - ``"mock"`` skips Group 2 and Group 4 HTTP/DB calls and passes sample test
    cases and a fake executor into Group 5's ``assess_submission``.
* ``MPLAB_MOCK_OUTCOME``: ``"pass"`` (default), ``"fail"``, or
  ``"compile_error"`` (used only in ``"mock"`` mode).
"""

from __future__ import annotations

import os
from typing import Any, Optional

from services.assessment.assessor import (
    AssessmentValidationError,
    assess_submission,
)
from services.assessment.execute_client import (
    ControllerBusyError,
    ExecuteClientError,
    execute_code,
)
from services.assessment.grading_client import (
    GradingClientError,
    GradingNotFoundError,
    fetch_grading,
)
from services.submissions.db import SubmissionStore

__all__ = [
    "ASSESS_MODE_ENV_VAR",
    "MOCK_OUTCOME_ENV_VAR",
    "AssessmentServiceError",
    "AssessmentUnavailableError",
    "assess_code",
    "assess_and_save",
]

ASSESS_MODE_ENV_VAR = "MPLAB_ASSESS_MODE"
MOCK_OUTCOME_ENV_VAR = "MPLAB_MOCK_OUTCOME"
_VALID_MODES = ("live", "mock")
_VALID_MOCK_OUTCOMES = ("pass", "fail", "compile_error")


class AssessmentServiceError(RuntimeError):
    """Raised when assessment fails before results can be saved."""

    def __init__(self, message: str, *, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class AssessmentUnavailableError(AssessmentServiceError):
    """Raised when Group 2, Group 4, or Group 5 cannot be reached / is busy.

    The submission stays saved with ``overall_status = 'not_tested'`` so a
    lecturer can click "Run tests again" later.
    """


def _resolve_mode(mode: Optional[str]) -> str:
    value = mode if mode is not None else os.environ.get(ASSESS_MODE_ENV_VAR, "live")
    value = value.strip().lower()
    if value not in _VALID_MODES:
        raise ValueError(f"{ASSESS_MODE_ENV_VAR} must be one of: {', '.join(_VALID_MODES)}")
    return value


def _resolve_mock_outcome(mock_outcome: Optional[str]) -> str:
    value = (
        mock_outcome
        if mock_outcome is not None
        else os.environ.get(MOCK_OUTCOME_ENV_VAR, "pass")
    )
    value = value.strip().lower()
    if value not in _VALID_MOCK_OUTCOMES:
        raise ValueError(
            f"{MOCK_OUTCOME_ENV_VAR} must be one of: {', '.join(_VALID_MOCK_OUTCOMES)}"
        )
    return value


def _is_positive_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _build_mock_grading(
    question_id: int,
    language: Optional[str],
    max_mark: Optional[int],
) -> dict[str, Any]:
    return {
        "question_id": question_id,
        "language": language or "go",
        "max_mark": max_mark if _is_positive_int(max_mark) else 10,
        "test_cases": [
            {
                "id": 1,
                "stdin": "1\n",
                "expected_stdout": "ok\n",
                "is_hidden": False,
                "sort_order": 1,
            },
            {
                "id": 2,
                "stdin": "2\n",
                "expected_stdout": "ok\n",
                "is_hidden": True,
                "sort_order": 2,
            },
        ],
    }


def _make_mock_execute_fn(outcome: str):
    def _mock_execute(*, language: str, source_code: str, stdin: str = "") -> dict[str, Any]:
        if outcome == "compile_error":
            return {
                "status": "compile_error",
                "stdout": "",
                "stderr": f"mock {language} compile error",
            }
        if outcome == "fail" and stdin == "2\n":
            return {
                "status": "success",
                "stdout": "wrong\n",
                "stderr": "",
            }
        return {
            "status": "success",
            "stdout": "ok\n",
            "stderr": "",
        }

    return _mock_execute


def assess_code(
    question_id: int,
    source_code: str,
    *,
    language: Optional[str] = None,
    max_mark: Optional[int] = None,
    mode: Optional[str] = None,
    mock_outcome: Optional[str] = None,
) -> dict[str, Any]:
    """Run Group 5's ``assess_submission`` in ``live`` or ``mock`` mode."""
    selected_mode = _resolve_mode(mode)

    if selected_mode == "mock":
        outcome = _resolve_mock_outcome(mock_outcome)
        grading = _build_mock_grading(question_id, language, max_mark)
        execute_fn = _make_mock_execute_fn(outcome)
        return assess_submission(source_code, grading, execute_fn=execute_fn)

    # Live mode: fetch grading from Group 4 and execute via Group 2
    try:
        grading = fetch_grading(question_id)
    except GradingNotFoundError as exc:
        raise AssessmentServiceError(str(exc), status_code=404) from exc
    except GradingClientError as exc:
        raise AssessmentUnavailableError(
            str(exc), status_code=exc.status_code or 502
        ) from exc

    if language and grading.get("language"):
        if str(grading["language"]).lower() != str(language).lower():
            raise AssessmentServiceError(
                f"Question {question_id} requires language "
                f"'{grading['language']}', not '{language}'",
                status_code=400,
            )

    try:
        return assess_submission(source_code, grading, execute_fn=execute_code)
    except ControllerBusyError as exc:
        raise AssessmentUnavailableError(str(exc), status_code=503) from exc
    except ExecuteClientError as exc:
        raise AssessmentUnavailableError(
            str(exc), status_code=exc.status_code or 502
        ) from exc
    except AssessmentValidationError as exc:
        raise AssessmentServiceError(str(exc), status_code=400) from exc


def assess_and_save(
    store: SubmissionStore,
    submission_id: int,
    *,
    mode: Optional[str] = None,
    mock_outcome: Optional[str] = None,
) -> dict[str, Any]:
    """Load a submission, assess it, and persist results via ``store``.

    If assessment fails, ``save_assessment`` is NOT called, so the submission
    remains ``overall_status = 'not_tested'``.

    Note: returns the ``role='lecturer'`` dict from ``save_assessment``.
    Student-facing routes in ``server.py`` must re-read with
    ``store.get_submission(submission_id, role='student')`` so hidden test
    cases stay masked.
    """
    submission = store.get_submission(
        submission_id, role="lecturer", include_results=False
    )
    result = assess_code(
        question_id=submission["question_id"],
        source_code=submission["source_code"],
        language=submission["language"],
        max_mark=submission.get("max_mark"),
        mode=mode,
        mock_outcome=mock_outcome,
    )
    return store.save_assessment(submission_id, result)