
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


def test_list_questions_counts_all_test_cases(storage, sample_question):
    questions = list_questions(storage=storage)

    # One visible and one hidden test case: both are counted.
    assert questions[0]["test_case_count"] == 2


def test_list_questions_counts_per_question(storage, sample_question):
    empty = storage.create_question(
        title="No Tests Yet",
        description="A question without test cases.",
        language="python",
        max_mark=5,
    )

    counts = {
        question["id"]: question["test_case_count"]
        for question in list_questions(storage=storage)
    }

    assert counts == {sample_question: 2, empty["id"]: 0}


def test_list_questions_counts_archived_questions(storage, sample_question):
    storage.archive_question(sample_question)

    questions = list_questions(include_archived=True, storage=storage)

    assert questions[0]["test_case_count"] == 2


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


def test_student_receives_visible_expected_outputs(storage, sample_question):
    question = get_question_for_student(sample_question, storage=storage)

    assert question["test_cases"][0]["stdin"] == "5 10\n"
    assert question["test_cases"][0]["expected_stdout"] == "15\n"


def test_student_does_not_receive_hidden_test_case_input(storage, sample_question):
    question = get_question_for_student(sample_question, storage=storage)

    assert all(
        test_case["stdin"] != "100 200\n"
        for test_case in question["test_cases"]
    )


def test_student_receives_hidden_test_count(storage, sample_question):
    question = get_question_for_student(sample_question, storage=storage)

    assert question["hidden_test_count"] == 1


def test_student_hidden_test_count_is_zero_without_hidden_cases(storage):
    question = storage.create_question(
        title="Echo",
        description="Print the input.",
        language="python",
        max_mark=5,
        test_cases=[
            {
                "stdin": "hi\n",
                "expected_stdout": "hi\n",
                "is_hidden": False,
                "sort_order": 1,
            },
        ],
    )

    student_view = get_question_for_student(question["id"], storage=storage)

    assert student_view["hidden_test_count"] == 0
    assert len(student_view["test_cases"]) == 1


def test_student_hidden_test_count_is_zero_without_test_cases(storage):
    question = storage.create_question(
        title="No Tests Yet",
        description="A question without test cases.",
        language="python",
        max_mark=5,
    )

    student_view = get_question_for_student(question["id"], storage=storage)

    assert student_view["hidden_test_count"] == 0
    assert student_view["test_cases"] == []


def test_student_view_never_contains_hidden_data(storage, sample_question):
    lecturer_view = get_question_for_lecturer(sample_question, storage=storage)
    hidden_case = next(
        case for case in lecturer_view["test_cases"] if case["is_hidden"]
    )

    student_view = get_question_for_student(sample_question, storage=storage)

    # Nothing identifying the hidden test case appears anywhere in the response.
    text = repr(student_view)
    assert hidden_case["stdin"] not in text
    assert hidden_case["expected_stdout"] not in text
    assert all(
        case["id"] != hidden_case["id"] and case["is_hidden"] is False
        for case in student_view["test_cases"]
    )


def test_student_view_only_hidden_cases(storage):
    question = storage.create_question(
        title="Secret",
        description="All tests are hidden.",
        language="python",
        max_mark=5,
        test_cases=[
            {
                "stdin": "secret-in-1",
                "expected_stdout": "secret-out-1",
                "is_hidden": True,
                "sort_order": 1,
            },
            {
                "stdin": "secret-in-2",
                "expected_stdout": "secret-out-2",
                "is_hidden": True,
                "sort_order": 2,
            },
        ],
    )

    student_view = get_question_for_student(question["id"], storage=storage)

    assert student_view["test_cases"] == []
    assert student_view["hidden_test_count"] == 2
    assert "secret" not in repr(student_view)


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
