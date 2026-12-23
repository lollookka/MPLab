"""Unit tests for Lecturer Question Management service (Group 4)."""

import pytest

from services.lecturer.question_service import (
    create_question,
    update_question,
    archive_question,
    unarchive_question,
    QuestionServiceError,
    QuestionServiceNotFoundError,
    QuestionServiceDatabaseError,
)

from services.lecturer.question_validation import ValidationError
from services.lecturer.question_storage import StorageError


@pytest.fixture
def valid_data():
    """Return a valid question with public and hidden test cases."""
    return {
        "title": "Add Two Numbers",
        "description": "Read two integers and print their sum.",
        "language": "python",
        "max_mark": 10,
        "test_cases": [
            {
                "stdin": "2 3",
                "expected_stdout": "5",
                "is_hidden": False,
                "sort_order": 1,
            },
            {
                "stdin": "10 20",
                "expected_stdout": "30",
                "is_hidden": True,
                "sort_order": 2,
            },
        ],
    }


# ---------------------------------------------------------
# Question creation
# ---------------------------------------------------------

def test_create_question(storage, valid_data):
    question = create_question(valid_data, storage=storage)

    assert question["id"] > 0
    assert question["title"] == valid_data["title"]
    assert question["description"] == valid_data["description"]
    assert question["language"] == "python"
    assert question["max_mark"] == 10
    assert question["is_archived"] is False
    assert len(question["test_cases"]) == 2

    saved = storage.get_question(
        question["id"],
        include_test_cases=True,
        include_hidden=True,
    )

    assert saved == question


def test_create_question_preserves_hidden_cases(storage, valid_data):
    question = create_question(valid_data, storage=storage)

    assert question["test_cases"][0]["is_hidden"] is False
    assert question["test_cases"][1]["is_hidden"] is True
    assert question["test_cases"][1]["expected_stdout"] == "30"


@pytest.mark.parametrize(
    "field",
    ["title", "description", "language", "max_mark", "test_cases"],
)
def test_create_missing_required_field(storage, valid_data, field):
    del valid_data[field]

    with pytest.raises(ValidationError) as exc:
        create_question(valid_data, storage=storage)

    assert any(error["field"] == field for error in exc.value.errors)
    assert storage.list_questions() == []


@pytest.mark.parametrize("language", ["Python", "invalid", "", "python3"])
def test_create_unsupported_language(storage, valid_data, language):
    valid_data["language"] = language

    with pytest.raises(ValidationError):
        create_question(valid_data, storage=storage)

    assert storage.list_questions() == []


@pytest.mark.parametrize("mark", [0, -1, True, 10.5, "10", None])
def test_create_invalid_max_mark(storage, valid_data, mark):
    valid_data["max_mark"] = mark

    with pytest.raises(ValidationError):
        create_question(valid_data, storage=storage)

    assert storage.list_questions() == []


def test_create_without_test_cases(storage, valid_data):
    valid_data["test_cases"] = []

    with pytest.raises(ValidationError):
        create_question(valid_data, storage=storage)

    assert storage.list_questions() == []


def test_create_invalid_test_case(storage, valid_data):
    valid_data["test_cases"][1]["is_hidden"] = "true"

    with pytest.raises(ValidationError) as exc:
        create_question(valid_data, storage=storage)

    assert any(
        error["field"] == "test_cases[1].is_hidden"
        for error in exc.value.errors
    )

    assert storage.list_questions() == []


def test_create_ignores_unknown_fields(storage, valid_data):
    valid_data["id"] = 999
    valid_data["is_archived"] = True
    valid_data["test_cases"][0]["unknown_field"] = "ignored"

    question = create_question(valid_data, storage=storage)

    assert question["id"] != 999
    assert question["is_archived"] is False
    assert "unknown_field" not in question["test_cases"][0]


# ---------------------------------------------------------
# Question updates
# ---------------------------------------------------------

def test_update_question(storage, valid_data):
    original = create_question(valid_data, storage=storage)

    updated = update_question(
        original["id"],
        {
            "title": "Updated Question",
            "description": "Updated description",
            "language": "java",
            "max_mark": 20,
        },
        storage=storage,
    )

    assert updated["id"] == original["id"]
    assert updated["title"] == "Updated Question"
    assert updated["description"] == "Updated description"
    assert updated["language"] == "java"
    assert updated["max_mark"] == 20

    assert storage.get_question(original["id"]) == updated


def test_partial_update(storage, valid_data):
    original = create_question(valid_data, storage=storage)

    updated = update_question(
        original["id"],
        {"title": "New Title"},
        storage=storage,
    )

    assert updated["title"] == "New Title"
    assert updated["description"] == original["description"]
    assert updated["language"] == original["language"]
    assert updated["max_mark"] == original["max_mark"]


def test_update_preserves_test_cases(storage, valid_data):
    original = create_question(valid_data, storage=storage)

    update_question(
        original["id"],
        {"title": "Edited Title"},
        storage=storage,
    )

    saved = storage.get_question(
        original["id"],
        include_test_cases=True,
        include_hidden=True,
    )

    assert saved["test_cases"] == original["test_cases"]


@pytest.mark.parametrize(
    "changes",
    [
        {},
        {"title": ""},
        {"language": "invalid"},
        {"max_mark": -5},
        {"description": None},
        {"test_cases": []},
    ],
)
def test_invalid_update(storage, valid_data, changes):
    original = create_question(valid_data, storage=storage)

    with pytest.raises(ValidationError):
        update_question(
            original["id"],
            changes,
            storage=storage,
        )

    saved = storage.get_question(
        original["id"],
        include_test_cases=True,
        include_hidden=True,
    )

    assert saved == original


def test_update_nonexistent_question(storage):
    with pytest.raises(QuestionServiceNotFoundError):
        update_question(
            9999,
            {"title": "New Title"},
            storage=storage,
        )


def test_replace_test_cases(storage, valid_data):
    original = create_question(valid_data, storage=storage)
    question_id = original["id"]

    new_cases = [
        {
            "stdin": "5 5",
            "expected_stdout": "10",
            "is_hidden": False,
            "sort_order": 1,
        }
    ]

    updated = update_question(
        question_id,
        {"test_cases": new_cases},
        storage=storage,
    )

    assert updated["id"] == question_id

    saved = storage.get_question(
        question_id,
        include_test_cases=True,
        include_hidden=True,
    )

    assert len(saved["test_cases"]) == 1
    assert saved["test_cases"][0]["stdin"] == "5 5"
    assert saved["test_cases"][0]["expected_stdout"] == "10"


def test_update_details_and_test_cases(storage, valid_data):
    original = create_question(valid_data, storage=storage)
    question_id = original["id"]

    updated = update_question(
        question_id,
        {
            "title": "Updated Question",
            "max_mark": 20,
            "test_cases": [
                {
                    "stdin": "4 6",
                    "expected_stdout": "10",
                    "is_hidden": True,
                    "sort_order": 1,
                }
            ],
        },
        storage=storage,
    )

    assert updated["id"] == question_id
    assert updated["title"] == "Updated Question"
    assert updated["max_mark"] == 20

    saved = storage.get_question(
        question_id,
        include_test_cases=True,
        include_hidden=True,
    )

    assert len(saved["test_cases"]) == 1
    assert saved["test_cases"][0]["stdin"] == "4 6"
    assert saved["test_cases"][0]["is_hidden"] is True


def test_invalid_test_case_update_preserves_question(
    storage, valid_data
):
    original = create_question(valid_data, storage=storage)
    question_id = original["id"]

    with pytest.raises(ValidationError):
        update_question(
            question_id,
            {
                "title": "Should Not Change",
                "test_cases": [],
            },
            storage=storage,
        )

    saved = storage.get_question(
        question_id,
        include_test_cases=True,
        include_hidden=True,
    )

    assert saved == original


# ---------------------------------------------------------
# Archive and unarchive
# ---------------------------------------------------------

def test_archive_question(storage, valid_data):
    original = create_question(valid_data, storage=storage)

    archived = archive_question(original["id"], storage=storage)

    assert archived["id"] == original["id"]
    assert archived["is_archived"] is True
    assert storage.list_questions() == []

    saved = storage.get_question(
        original["id"],
        include_test_cases=True,
        include_hidden=True,
    )

    assert saved["test_cases"] == original["test_cases"]
    assert saved["is_archived"] is True


def test_unarchive_question(storage, valid_data):
    original = create_question(valid_data, storage=storage)

    archive_question(original["id"], storage=storage)

    restored = unarchive_question(
        original["id"],
        storage=storage,
    )

    assert restored["id"] == original["id"]
    assert restored["is_archived"] is False
    assert len(storage.list_questions()) == 1


def test_archive_twice(storage, valid_data):
    original = create_question(valid_data, storage=storage)

    first = archive_question(original["id"], storage=storage)
    second = archive_question(original["id"], storage=storage)

    assert first == second


def test_unarchive_active_question(storage, valid_data):
    original = create_question(valid_data, storage=storage)

    restored = unarchive_question(
        original["id"],
        storage=storage,
    )

    assert restored["is_archived"] is False
    assert restored["updated_at"] == original["updated_at"]


def test_archive_nonexistent_question(storage):
    with pytest.raises(QuestionServiceNotFoundError):
        archive_question(9999, storage=storage)


def test_unarchive_nonexistent_question(storage):
    with pytest.raises(QuestionServiceNotFoundError):
        unarchive_question(9999, storage=storage)


# ---------------------------------------------------------
# Invalid question IDs
# ---------------------------------------------------------

@pytest.mark.parametrize("question_id", [0, -1, True, "1", 1.5, None])
def test_invalid_update_id(storage, question_id):
    with pytest.raises(ValidationError):
        update_question(
            question_id,
            {"title": "New Title"},
            storage=storage,
        )


@pytest.mark.parametrize("question_id", [0, -1, True, "1", 1.5, None])
def test_invalid_archive_id(storage, question_id):
    with pytest.raises(ValidationError):
        archive_question(question_id, storage=storage)


@pytest.mark.parametrize("question_id", [0, -1, True, "1", 1.5, None])
def test_invalid_unarchive_id(storage, question_id):
    with pytest.raises(ValidationError):
        unarchive_question(question_id, storage=storage)


# ---------------------------------------------------------
# Database error handling
# ---------------------------------------------------------

def database_failure(*args, **kwargs):
    raise StorageError("Simulated database failure")


def test_create_database_error(storage, valid_data, monkeypatch):
    monkeypatch.setattr(
        storage,
        "create_question",
        database_failure,
    )

    with pytest.raises(QuestionServiceDatabaseError):
        create_question(valid_data, storage=storage)


def test_update_database_error(storage, valid_data, monkeypatch):
    original = create_question(valid_data, storage=storage)

    monkeypatch.setattr(
        storage,
        "update_question",
        database_failure,
    )

    with pytest.raises(QuestionServiceDatabaseError):
        update_question(
            original["id"],
            {"title": "Updated Title"},
            storage=storage,
        )


def test_archive_database_error(storage, valid_data, monkeypatch):
    original = create_question(valid_data, storage=storage)

    monkeypatch.setattr(
        storage,
        "archive_question",
        database_failure,
    )

    with pytest.raises(QuestionServiceDatabaseError):
        archive_question(original["id"], storage=storage)


def test_unarchive_database_error(storage, valid_data, monkeypatch):
    original = create_question(valid_data, storage=storage)

    monkeypatch.setattr(
        storage,
        "unarchive_question",
        database_failure,
    )

    with pytest.raises(QuestionServiceDatabaseError):
        unarchive_question(original["id"], storage=storage)


def test_create_huge_max_mark_raises_service_error(storage, valid_data):
    # Passes validation (a positive int) but does not fit in SQLite INTEGER.
    valid_data["max_mark"] = 2**63

    with pytest.raises(QuestionServiceDatabaseError):
        create_question(valid_data, storage=storage)

    assert storage.list_questions() == []


def test_update_huge_max_mark_raises_service_error(storage, valid_data):
    original = create_question(valid_data, storage=storage)

    with pytest.raises(QuestionServiceDatabaseError):
        update_question(
            original["id"],
            {"max_mark": 2**63},
            storage=storage,
        )

    assert storage.get_question(original["id"])["max_mark"] == 10
