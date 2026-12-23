"""Input validation for Lecturer Question Management (Group 4).

Run these checks BEFORE calling ``question_storage.py``: storage saves
whatever it is given and only rejects what SQLite itself rejects.

Rules (agreed with Group 5)
---------------------------
Question:
* ``title``, ``description``: non-empty strings (whitespace-only is empty).
* ``language``: exactly one of ``SUPPORTED_LANGUAGES`` (lowercase, as in
  API_SPEC.md Section 4). ``"Python"`` or ``" python"`` are rejected.
* ``max_mark``: positive integer. ``True``, ``10.0``, ``"10"``, ``0`` and
  negative numbers are rejected.
* ``test_cases``: a list with at least one test case.

Test case:
* ``stdin``, ``expected_stdout``: strings (``""`` is allowed, e.g. a
  program that reads no input).
* ``is_hidden``: bool (``0`` / ``1`` / ``"true"`` are rejected).
* ``sort_order``: positive integer (``True`` is rejected).

Every check runs and ALL problems are reported together, not just the first.
Fields that are not part of the rules are ignored (not checked, not removed).

Functions
---------
* ``validate_question(data)``         -- full check for create.
* ``validate_question_update(data)``  -- only checks the fields that are sent;
  at least one updatable field must be sent.
* ``validate_test_case(data)``        -- full check of one test case.

Each returns ``data`` unchanged if it is valid, otherwise raises
``ValidationError``.

Errors
------
``ValidationError`` subclasses ``ValueError``. ``exc.errors`` is a list of
``{"field": ..., "message": ...}`` dicts, e.g.::

    [{"field": "language", "message": "must be one of: c, cpp, ..."},
     {"field": "test_cases[1].is_hidden", "message": "must be a boolean"}]

A test-case field inside a question is named ``test_cases[<index>].<field>``.
If ``data`` itself is not a dict, the single error has field ``"data"``.
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "SUPPORTED_LANGUAGES",
    "QUESTION_FIELDS",
    "TEST_CASE_FIELDS",
    "ValidationError",
    "validate_question",
    "validate_question_update",
    "validate_test_case",
]

# API_SPEC.md Section 4 -- exact lowercase values.
SUPPORTED_LANGUAGES = (
    "c",
    "cpp",
    "java",
    "python",
    "javascript",
    "go",
    "ruby",
    "php",
    "haskell",
    "prolog",
)

QUESTION_FIELDS = ("title", "description", "language", "max_mark", "test_cases")
TEST_CASE_FIELDS = ("stdin", "expected_stdout", "is_hidden", "sort_order")

_MISSING = "is required"


class ValidationError(ValueError):
    """Input failed validation. ``errors`` lists every problem found."""

    def __init__(self, errors: list[dict[str, str]]):
        self.errors = errors
        details = "; ".join(f"{e['field']}: {e['message']}" for e in errors)
        super().__init__(f"Validation failed: {details}")


# ---------------------------------------------------------------------------
# Single-value checks. Each returns an error message, or None if valid.
# ---------------------------------------------------------------------------
def _is_positive_int(value: Any) -> bool:
    # bool is a subclass of int in Python, so True would otherwise pass as 1.
    return isinstance(value, int) and not isinstance(value, bool) and value > 0


def _check_non_empty_string(value: Any) -> str | None:
    if not isinstance(value, str):
        return "must be a string"
    if not value.strip():
        return "must not be empty"
    return None


def _check_string(value: Any) -> str | None:
    return None if isinstance(value, str) else "must be a string"


def _check_language(value: Any) -> str | None:
    if isinstance(value, str) and value in SUPPORTED_LANGUAGES:
        return None
    return "must be one of: " + ", ".join(SUPPORTED_LANGUAGES)


def _check_positive_int(value: Any) -> str | None:
    return None if _is_positive_int(value) else "must be a positive integer"


def _check_bool(value: Any) -> str | None:
    return None if isinstance(value, bool) else "must be a boolean"


_QUESTION_CHECKS = {
    "title": _check_non_empty_string,
    "description": _check_non_empty_string,
    "language": _check_language,
    "max_mark": _check_positive_int,
}

_TEST_CASE_CHECKS = {
    "stdin": _check_string,
    "expected_stdout": _check_string,
    "is_hidden": _check_bool,
    "sort_order": _check_positive_int,
}


# ---------------------------------------------------------------------------
# Collectors. Each appends to ``errors`` instead of raising.
# ---------------------------------------------------------------------------
def _error(field: str, message: str) -> dict[str, str]:
    return {"field": field, "message": message}


def _collect_fields(
    data: dict[str, Any],
    checks: dict[str, Any],
    errors: list[dict[str, str]],
    *,
    prefix: str = "",
    partial: bool = False,
) -> None:
    for field, check in checks.items():
        if field not in data:
            if not partial:
                errors.append(_error(prefix + field, _MISSING))
            continue
        message = check(data[field])
        if message:
            errors.append(_error(prefix + field, message))


def _collect_test_case(data: Any, prefix: str, errors: list[dict[str, str]]) -> None:
    if not isinstance(data, dict):
        errors.append(_error(prefix.rstrip(".") or "data", "must be an object"))
        return
    _collect_fields(data, _TEST_CASE_CHECKS, errors, prefix=prefix)


def _collect_test_cases(value: Any, errors: list[dict[str, str]]) -> None:
    if not isinstance(value, list):
        errors.append(_error("test_cases", "must be a list"))
        return
    if not value:
        errors.append(_error("test_cases", "must contain at least one test case"))
        return
    for index, test_case in enumerate(value):
        _collect_test_case(test_case, f"test_cases[{index}].", errors)


def _raise_if_any(errors: list[dict[str, str]]) -> None:
    if errors:
        raise ValidationError(errors)


def _require_dict(data: Any) -> None:
    if not isinstance(data, dict):
        raise ValidationError([_error("data", "must be an object")])


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def validate_question(data: Any) -> dict[str, Any]:
    """Validate a complete question for creation (all fields required).

    Returns ``data`` unchanged if valid; raises ValidationError listing every
    problem otherwise.
    """
    _require_dict(data)
    errors: list[dict[str, str]] = []
    _collect_fields(data, _QUESTION_CHECKS, errors)
    if "test_cases" in data:
        _collect_test_cases(data["test_cases"], errors)
    else:
        errors.append(_error("test_cases", _MISSING))
    _raise_if_any(errors)
    return data


def validate_question_update(data: Any) -> dict[str, Any]:
    """Validate a partial question update: only the fields sent are checked.

    Updatable fields are ``QUESTION_FIELDS``. At least one of them must be
    sent. A field sent as ``None`` is invalid (leave it out to keep the
    current value). If ``test_cases`` is sent it must be a non-empty list of
    valid test cases, as on create.

    Returns ``data`` unchanged if valid; raises ValidationError otherwise.
    """
    _require_dict(data)
    if not any(field in data for field in QUESTION_FIELDS):
        raise ValidationError(
            [_error("data", "must contain at least one of: " + ", ".join(QUESTION_FIELDS))]
        )
    errors: list[dict[str, str]] = []
    _collect_fields(data, _QUESTION_CHECKS, errors, partial=True)
    if "test_cases" in data:
        _collect_test_cases(data["test_cases"], errors)
    _raise_if_any(errors)
    return data


def validate_test_case(data: Any) -> dict[str, Any]:
    """Validate one complete test case (all four fields required).

    Returns ``data`` unchanged if valid; raises ValidationError otherwise.
    """
    _require_dict(data)
    errors: list[dict[str, str]] = []
    _collect_test_case(data, "", errors)
    _raise_if_any(errors)
    return data
