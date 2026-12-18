"""Validation for grading payloads (Group 5 / Group 4 agreement)."""

from __future__ import annotations

from typing import Any


class AssessmentValidationError(ValueError):
    """Grading input cannot be assessed (e.g. invalid max_mark or no test cases)."""


def validate_max_mark(value: Any) -> int:
    """``max_mark`` must be a positive integer (not bool, float, or zero)."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise AssessmentValidationError("max_mark must be a positive integer")
    if value <= 0:
        raise AssessmentValidationError("max_mark must be a positive integer")
    return value


def validate_test_cases_present(test_cases: list[Any]) -> None:
    if len(test_cases) == 0:
        raise AssessmentValidationError("question has no test cases and cannot be graded")