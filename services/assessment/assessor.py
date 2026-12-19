"""Grade student source code against lecturer test cases (Group 5, Phase A).

Phase A accepts a grading payload and a caller-supplied ``execute_fn`` so unit tests
can mock execution. Phase B will fetch grading from Group 4 and call Group 2's controller.
"""

from __future__ import annotations

from typing import Any, Callable

from services.assessment.compare import outputs_match
from services.assessment.validation import (
    AssessmentValidationError,
    validate_max_mark,
    validate_test_cases_present,
)

ExecuteFn = Callable[..., dict[str, Any]]

__all__ = ["AssessmentValidationError", "assess_submission", "sanitize_results_for_student"]

HIDDEN_FAILURE_MESSAGE = "Hidden test case failed."


def _sorted_cases(test_cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(test_cases, key=lambda t: (t.get("sort_order", 0), t.get("id", 0)))


def _failure_message(*, hidden: bool, status: str, stderr: str) -> str:
    if hidden:
        return HIDDEN_FAILURE_MESSAGE
    if status == "success":
        return "Output did not match expected result."
    err = (stderr or "").strip()
    return err.splitlines()[0] if err else f"Execution status: {status}"


def _evaluate_case(
    *,
    language: str,
    source_code: str,
    case: dict[str, Any],
    execute_fn: ExecuteFn,
) -> dict[str, Any]:
    run = execute_fn(
        language=language,
        source_code=source_code,
        stdin=case.get("stdin", ""),
    )
    status = run.get("status", "internal_error")
    passed = status == "success" and outputs_match(
        run.get("stdout", ""), case.get("expected_stdout", "")
    )
    row: dict[str, Any] = {
        "test_case_id": case["id"],
        "passed": passed,
        "is_hidden": bool(case.get("is_hidden", False)),
        "status": status,
    }
    if not passed:
        row["message"] = _failure_message(
            hidden=row["is_hidden"],
            status=status,
            stderr=run.get("stderr", ""),
        )
    return row


def sanitize_results_for_student(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Hide expected/actual detail for failed hidden cases (Group 4 policy)."""
    safe: list[dict[str, Any]] = []
    for r in results:
        item = dict(r)
        if item.get("is_hidden") and not item.get("passed"):
            item["message"] = HIDDEN_FAILURE_MESSAGE
            item.pop("actual_stdout", None)
            item.pop("expected_stdout", None)
        safe.append(item)
    return safe


def assess_submission(
    source_code: str,
    grading: dict[str, Any],
    *,
    execute_fn: ExecuteFn,
) -> dict[str, Any]:
    """
    Run every test case in ``grading`` and return an aggregate assessment result.

    ``grading`` must include ``language``, ``max_mark``, and ``test_cases``.
    ``question_id`` is echoed when present.
    """
    language = grading.get("language")
    test_cases = grading.get("test_cases")
    if not language or test_cases is None:
        raise AssessmentValidationError("grading must include language and test_cases")
    if grading.get("max_mark") is None:
        raise AssessmentValidationError("grading must include max_mark")

    max_mark = validate_max_mark(grading["max_mark"])
    cases = _sorted_cases(list(test_cases))
    validate_test_cases_present(cases)
    results: list[dict[str, Any]] = []
    passed_count = 0
    for case in cases:
        row = _evaluate_case(
            language=str(language),
            source_code=source_code,
            case=case,
            execute_fn=execute_fn,
        )
        if row["passed"]:
            passed_count += 1
        results.append(row)

    total = len(cases)
    score = round((passed_count / total) * max_mark, 2)
    question_id = grading.get("question_id", grading.get("id"))

    return {
        "question_id": question_id,
        "passed": passed_count,
        "total": total,
        "max_mark": max_mark,
        "score": score,
        "results": results,
    }