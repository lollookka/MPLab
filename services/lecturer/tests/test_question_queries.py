
import pytest

from services.lecturer.question_queries import (
    get_grading,
    get_question_for_lecturer,
    get_question_for_student,
    list_questions,
)
from services.lecturer.question_storage import QuestionNotFoundError


@pytest.fixture
def sample_question(storage):
    question = storage.create_question(
        title="Add Two Numbers",
        description="Write a program to add two numbers.",
        language="python",
        max_mark=10,
        test_cases=[
            {
                "stdin": "5 10\n",
                "expected_stdout": "15\n",
                "is_hidden": False,
                "sort_order": 1,
            },
            {
                "stdin": "100 200\n",
                "expected_stdout": "300\n",
                "is_hidden": True,
                "sort_order": 2,
            },
        ],
    )
    return question["id"]


# List questions

def test_list_questions_returns_question_summaries(storage, sample_question):
    questions = list_questions(storage=storage)

    assert len(questions) == 1
    assert questions[0]["id"] == sample_question
    assert "test_cases" not in questions[0]


def test_list_questions_excludes_archived_by_default(storage, sample_question):
    storage.archive_question(sample_question)

    assert list_questions(storage=storage) == []


def test_list_questions_can_include_archived(storage, sample_question):
    storage.archive_question(sample_question)

    questions = list_questions(include_archived=True, storage=storage)

    assert len(questions) == 1
    assert questions[0]["id"] == sample_question


# Student queries

def test_student_receives_only_public_test_cases(storage, sample_question):
    question = get_question_for_student(sample_question, storage=storage)

    assert len(question["test_cases"]) == 1
    assert question["test_cases"][0]["is_hidden"] is False


def test_student_does_not_receive_expected_outputs(storage, sample_question):
    question = get_question_for_student(sample_question, storage=storage)

    for test_case in question["test_cases"]:
        assert "expected_stdout" not in test_case


def test_student_does_not_receive_hidden_test_case_input(storage, sample_question):
    question = get_question_for_student(sample_question, storage=storage)

    assert all(
        test_case["stdin"] != "100 200\n"
        for test_case in question["test_cases"]
    )


# Lecturer queries

def test_lecturer_receives_all_test_cases(storage, sample_question):
    question = get_question_for_lecturer(sample_question, storage=storage)

    assert len(question["test_cases"]) == 2


def test_lecturer_receives_hidden_expected_output(storage, sample_question):
    question = get_question_for_lecturer(sample_question, storage=storage)

    hidden_case = next(
        case for case in question["test_cases"] if case["is_hidden"]
    )
    assert hidden_case["expected_stdout"] == "300\n"


# Grading queries

def test_grading_returns_required_question_information(storage, sample_question):
    grading = get_grading(sample_question, storage=storage)

    assert grading["question_id"] == sample_question
    assert grading["language"] == "python"
    assert grading["max_mark"] == 10
    assert len(grading["test_cases"]) == 2


def test_grading_includes_hidden_expected_outputs(storage, sample_question):
    grading = get_grading(sample_question, storage=storage)

    hidden_case = next(
        case for case in grading["test_cases"] if case["is_hidden"]
    )
    assert hidden_case["expected_stdout"] == "300\n"


# Not-found handling

@pytest.mark.parametrize(
    "query_function",
    [
        get_question_for_student,
        get_question_for_lecturer,
        get_grading,
    ],
)
def test_query_functions_handle_missing_question(storage, query_function):
    with pytest.raises(QuestionNotFoundError):
        query_function(999, storage=storage)
