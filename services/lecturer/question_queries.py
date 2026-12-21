
from typing import Any

from services.lecturer.question_storage import QuestionStorage


def list_questions(
    include_archived: bool = False,
    storage: QuestionStorage | None = None,
) -> list[dict[str, Any]]:
    """Return question summaries, excluding archived questions by default."""
    storage = storage or QuestionStorage()

    return storage.list_questions(include_archived=include_archived)


def get_question_for_student(
    question_id: int,
    storage: QuestionStorage | None = None,
) -> dict[str, Any]:
    """Return a question without hidden test cases or expected outputs."""
    storage = storage or QuestionStorage()

    question = storage.get_question(
        question_id,
        include_test_cases=True,
        include_hidden=False,
    )

    for test_case in question.get("test_cases", []):
        test_case.pop("expected_stdout", None)

    return question


def get_question_for_lecturer(
    question_id: int,
    storage: QuestionStorage | None = None,
) -> dict[str, Any]:
    """Return a question with all test cases and expected outputs."""
    storage = storage or QuestionStorage()

    return storage.get_question(
        question_id,
        include_test_cases=True,
        include_hidden=True,
    )


def get_grading(
    question_id: int,
    storage: QuestionStorage | None = None,
) -> dict[str, Any]:
    """Return the question information required by the grading service."""
    storage = storage or QuestionStorage()

    question = storage.get_question(
        question_id,
        include_test_cases=True,
        include_hidden=True,
    )

    return {
        "question_id": question["id"],
        "language": question["language"],
        "max_mark": question["max_mark"],
        "test_cases": question["test_cases"],
    }

