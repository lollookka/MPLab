
from typing import Any

from services.lecturer.question_storage import QuestionStorage


def list_questions(
    include_archived: bool = False,
    storage: QuestionStorage | None = None,
) -> list[dict[str, Any]]:
    """Return question summaries, excluding archived questions by default.

    Each summary has a ``test_case_count``: the number of test cases of the
    question, hidden ones included. The test cases themselves are not returned.
    """
    storage = storage or QuestionStorage()

    questions = storage.list_questions(include_archived=include_archived)

    for question in questions:
        question["test_case_count"] = len(
            storage.list_test_cases(question["id"], include_hidden=True)
        )

    return questions


def get_question_for_student(
    question_id: int,
    storage: QuestionStorage | None = None,
) -> dict[str, Any]:
    """Return a question as a student may see it.

    Visible test cases are returned in full, including ``expected_stdout``.
    Hidden test cases are removed completely; only their number is given,
    as ``hidden_test_count``.
    """
    storage = storage or QuestionStorage()

    question = storage.get_question(
        question_id,
        include_test_cases=True,
        include_hidden=True,
    )

    test_cases = question.pop("test_cases")
    question["test_cases"] = [
        test_case for test_case in test_cases if not test_case["is_hidden"]
    ]
    question["hidden_test_count"] = len(test_cases) - len(question["test_cases"])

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

