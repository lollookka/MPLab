"""Platform wiring for assessment."""

from __future__ import annotations

from typing import Any

from services.assessment.assessor import assess_submission
from services.assessment.execute_client import execute_code
from services.assessment.grading_client import fetch_grading

__all__ = ["assess_question"]


def assess_question(question_id: int, source_code: str) -> dict[str, Any]:
    grading = fetch_grading(question_id)
    return assess_submission(
        source_code,
        grading,
        execute_fn=execute_code,
    )
