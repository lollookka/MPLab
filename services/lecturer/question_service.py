"""Lecturer Question Management service (Group 4).

Coordinates input validation and question storage.
Supports creation, editing, archiving and unarchiving.
"""

from typing import Any

from services.lecturer.question_storage import (
    QuestionStorage,
    NotFoundError,
    StorageError,
)

from services.lecturer.question_validation import (
    ValidationError,
    validate_question,
    validate_question_update,
    TEST_CASE_FIELDS,
)


class QuestionServiceError(Exception):
    """Base exception for question service failures."""


class QuestionServiceNotFoundError(QuestionServiceError):
    """The requested question does not exist."""


class QuestionServiceDatabaseError(QuestionServiceError):
    """A database operation failed."""


def _validate_question_id(question_id: int) -> None:
    """Ensure the question ID is a positive integer."""
    if (
        not isinstance(question_id, int)
        or isinstance(question_id, bool)
        or question_id <= 0
    ):
        raise ValidationError([
            {
                "field": "question_id",
                "message": "must be a positive integer",
            }
        ])


def _clean_test_cases(test_cases):
    """Pass only recognised test-case fields to storage."""
    return [
        {field: case[field] for field in TEST_CASE_FIELDS}
        for case in test_cases
    ]


def create_question(
    data: dict[str, Any],
    storage: QuestionStorage | None = None,
) -> dict[str, Any]:
    """Validate and create a question with its test cases."""
    validate_question(data)

    try:
        storage = storage if storage is not None else QuestionStorage()

        return storage.create_question(
            title=data["title"],
            description=data["description"],
            language=data["language"],
            max_mark=data["max_mark"],
            test_cases=_clean_test_cases(data["test_cases"]),
        )

    except StorageError as exc:
        raise QuestionServiceDatabaseError(
            "Database error while creating question"
        ) from exc


def update_question(
    question_id: int,
    data: dict[str, Any],
    storage: QuestionStorage | None = None,
) -> dict[str, Any]:
    """Validate and atomically update question details and test cases."""
    _validate_question_id(question_id)
    validate_question_update(data)

    changes = {
        field: data[field]
        for field in (
            "title",
            "description",
            "language",
            "max_mark",
        )
        if field in data
    }

    if "test_cases" in data:
        changes["test_cases"] = _clean_test_cases(
            data["test_cases"]
        )

    try:
        storage = storage if storage is not None else QuestionStorage()

        return storage.update_question(
            question_id,
            **changes,
        )

    except NotFoundError as exc:
        raise QuestionServiceNotFoundError(
            f"Question {question_id} not found"
        ) from exc

    except StorageError as exc:
        raise QuestionServiceDatabaseError(
            "Database error while updating question"
        ) from exc


def archive_question(
    question_id: int,
    storage: QuestionStorage | None = None,
) -> dict[str, Any]:
    """Archive a question without permanently deleting it."""
    _validate_question_id(question_id)

    try:
        storage = storage if storage is not None else QuestionStorage()

        return storage.archive_question(question_id)

    except NotFoundError as exc:
        raise QuestionServiceNotFoundError(
            f"Question {question_id} not found"
        ) from exc

    except StorageError as exc:
        raise QuestionServiceDatabaseError(
            "Database error while archiving question"
        ) from exc


def unarchive_question(
    question_id: int,
    storage: QuestionStorage | None = None,
) -> dict[str, Any]:
    """Restore an archived question to active status."""
    _validate_question_id(question_id)

    try:
        storage = storage if storage is not None else QuestionStorage()

        return storage.unarchive_question(question_id)

    except NotFoundError as exc:
        raise QuestionServiceNotFoundError(
            f"Question {question_id} not found"
        ) from exc

    except StorageError as exc:
        raise QuestionServiceDatabaseError(
            "Database error while unarchiving question"
        ) from exc
