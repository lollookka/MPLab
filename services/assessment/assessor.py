"""Grade student source code against lecturer test cases (Group 5, Phase A).

Phase A accepts a grading payload and a caller-supplied ``execute_fn`` so unit tests
can mock execution. Phase B will fetch grading from Group 4 and call Group 2's controller.
"""

from __future__ import annotations

from datetime import datetime, timezone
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
NOT_RUN_COMPILE_MESSAGE = "Not run: code did not compile"
_STUDENT_HIDDEN_FIELDS = ("stdin", "expected_stdout", "actual_stdout", "stderr")


def _sorted_cases(test_cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(test_cases, key=lambda t: (t.get("sort_order", 0), t.get("id", 0)))


def _graded_at_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _failure_message(*, hidden: bool, status: str, stderr: str) -> str:
    if hidden:
        return HIDDEN_FAILURE_MESSAGE
    if status == "success":
        return "Output did not match expected result."
    err = (stderr or "").strip()
    return err.splitlines()[0] if err else f"Execution status: {status}"


def _case_io_fields(case: dict[str, Any]) -> dict[str, Any]:
    return {
        "stdin": case.get("stdin", ""),
        "expected_stdout": case.get("expected_stdout", ""),
    }


def _run_detail_fields(run: dict[str, Any], *, actual_stdout: str | None = None) -> dict[str, Any]:
    return {
        "exit_code": run.get("exit_code"),
        "execution_time_ms": run.get("execution_time_ms"),
        "stderr": run.get("stderr", ""),
        "actual_stdout": run.get("stdout", "") if actual_stdout is None else actual_stdout,
    }


def _skipped_after_compile_row(case: dict[str, Any]) -> dict[str, Any]:
    return {
        "test_case_id": case["id"],
        "passed": False,
        "is_hidden": bool(case.get("is_hidden", False)),
        "status": "compile_error",
        **_case_io_fields(case),
        "exit_code": None,
        "execution_time_ms": None,
        "actual_stdout": None,
        "stderr": None,
        "message": NOT_RUN_COMPILE_MESSAGE,
    }


def _evaluate_case(
    *,
    language: str,
    source_code: str,
    case: dict[str, Any],
    execute_fn: ExecuteFn,
) -> tuple[dict[str, Any], dict[str, Any]]:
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
        **_case_io_fields(case),
        **_run_detail_fields(run),
    }
    if not passed:
        row["message"] = _failure_message(
            hidden=row["is_hidden"],
            status=status,
            stderr=run.get("stderr", ""),
        )
    return row, run


def _zero_passed_rows_on_compile_abort(results: list[dict[str, Any]]) -> None:
    """Align per-test ``passed`` with top-level ``passed: 0`` on compile-stop."""
    for row in results:
        if row.get("passed"):
            row["passed"] = False


def sanitize_results_for_student(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Hide I/O detail for hidden tests; generic message on failed hidden cases."""
    safe: list[dict[str, Any]] = []
    for r in results:
        item = dict(r)
        if item.get("is_hidden"):
            for key in _STUDENT_HIDDEN_FIELDS:
                item.pop(key, None)
            if not item.get("passed"):
                item["message"] = HIDDEN_FAILURE_MESSAGE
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
    compile_stopped = False
    compile_stderr: str | None = None

    for case in cases:
        if compile_stopped:
            results.append(_skipped_after_compile_row(case))
            continue

        row, run = _evaluate_case(
            language=str(language),
            source_code=source_code,
            case=case,
            execute_fn=execute_fn,
        )
        results.append(row)
        if row["status"] == "compile_error":
            err_text = (run.get("stderr") or "").strip()
            compile_stderr = err_text or None
            compile_stopped = True
            continue
        if row["passed"]:
            passed_count += 1

    total = len(cases)
    question_id = grading.get("question_id", grading.get("id"))

    if compile_stopped:
        _zero_passed_rows_on_compile_abort(results)
        return {
            "question_id": question_id,
            "overall_status": "compile_error",
            "passed": 0,
            "total": total,
            "max_mark": max_mark,
            "score": 0.0,
            "compile_stderr": compile_stderr,
            "graded_at": _graded_at_iso(),
            "results": results,
        }

    score = round((passed_count / total) * max_mark, 2)
    return {
        "question_id": question_id,
        "overall_status": "graded",
        "passed": passed_count,
        "total": total,
        "max_mark": max_mark,
        "score": score,
        "compile_stderr": None,
        "graded_at": _graded_at_iso(),
        "results": results,
    }