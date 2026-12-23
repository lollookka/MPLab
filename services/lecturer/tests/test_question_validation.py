"""Tests for question_validation.py (README Sections 7.4 and 10.1/10.2).

Run from the repository root:  python -m pytest services/lecturer/tests
"""

import copy

import pytest

from services.lecturer.question_validation import (
    QUESTION_FIELDS,
    SUPPORTED_LANGUAGES,
    TEST_CASE_FIELDS,
    ValidationError,
    validate_question,
    validate_question_update,
    validate_test_case,
)

VALID_TEST_CASE = {
    "stdin": "5 10\n",
    "expected_stdout": "15\n",
    "is_hidden": False,
    "sort_order": 1,
}

VALID_QUESTION = {
    "title": "Add Two Numbers",
    "description": "Read two numbers and print their sum.",
    "language": "python",
    "max_mark": 10,
    "test_cases": [
        VALID_TEST_CASE,
        {"stdin": "1 2\n", "expected_stdout": "3\n", "is_hidden": True, "sort_order": 2},
    ],
}

# Values that are not positive integers (bool is a subclass of int in Python).
BAD_POSITIVE_INTS = [0, -1, -10, True, False, 1.0, 10.5, "10", None, [1]]
BAD_STRINGS = [None, 1, 1.5, True, [], {}, b"bytes"]
BAD_BOOLS = [0, 1, "true", "false", None, "", 1.0]


def make_question(**overrides):
    data = copy.deepcopy(VALID_QUESTION)
    data.update(overrides)
    return data


def make_test_case(**overrides):
    data = dict(VALID_TEST_CASE)
    data.update(overrides)
    return data


def errors_of(func, data):
    with pytest.raises(ValidationError) as exc_info:
        func(data)
    return exc_info.value.errors


def fields_of(func, data):
    return [e["field"] for e in errors_of(func, data)]


# ---------------------------------------------------------------------------
# ValidationError
# ---------------------------------------------------------------------------
class TestValidationError:
    def test_is_value_error(self):
        assert issubclass(ValidationError, ValueError)

    def test_errors_have_field_and_message(self):
        errors = errors_of(validate_question, make_question(title=""))
        assert errors == [{"field": "title", "message": "must not be empty"}]

    def test_str_mentions_every_error(self):
        with pytest.raises(ValidationError) as exc_info:
            validate_question(make_question(title="", max_mark=0))
        text = str(exc_info.value)
        assert "title: must not be empty" in text
        assert "max_mark: must be a positive integer" in text

    def test_constants(self):
        assert SUPPORTED_LANGUAGES == (
            "c", "cpp", "java", "python", "javascript",
            "go", "ruby", "php", "haskell", "prolog",
        )
        assert QUESTION_FIELDS == ("title", "description", "language", "max_mark", "test_cases")
        assert TEST_CASE_FIELDS == ("stdin", "expected_stdout", "is_hidden", "sort_order")


# ---------------------------------------------------------------------------
# validate_question (create)
# ---------------------------------------------------------------------------
class TestValidateQuestion:
    def test_valid_question_returns_data_unchanged(self):
        data = make_question()
        before = copy.deepcopy(data)
        assert validate_question(data) is data
        assert data == before

    @pytest.mark.parametrize("language", SUPPORTED_LANGUAGES)
    def test_every_supported_language(self, language):
        validate_question(make_question(language=language))

    @pytest.mark.parametrize(
        "language",
        ["Python", "PYTHON", " python", "python ", "python3", "c++", "C", "js",
         "node", "rust", "", None, 1, ["python"]],
    )
    def test_unsupported_language(self, language):
        errors = errors_of(validate_question, make_question(language=language))
        assert [e["field"] for e in errors] == ["language"]
        assert "python" in errors[0]["message"]  # lists the allowed values

    @pytest.mark.parametrize("field", ["title", "description"])
    @pytest.mark.parametrize("value", ["", "   ", "\n\t "])
    def test_empty_title_and_description(self, field, value):
        errors = errors_of(validate_question, make_question(**{field: value}))
        assert errors == [{"field": field, "message": "must not be empty"}]

    @pytest.mark.parametrize("field", ["title", "description"])
    @pytest.mark.parametrize("value", BAD_STRINGS)
    def test_title_and_description_must_be_strings(self, field, value):
        errors = errors_of(validate_question, make_question(**{field: value}))
        assert errors == [{"field": field, "message": "must be a string"}]

    @pytest.mark.parametrize("max_mark", [1, 10, 100, 10**6])
    def test_valid_max_mark(self, max_mark):
        validate_question(make_question(max_mark=max_mark))

    @pytest.mark.parametrize("max_mark", BAD_POSITIVE_INTS)
    def test_invalid_max_mark(self, max_mark):
        errors = errors_of(validate_question, make_question(max_mark=max_mark))
        assert errors == [{"field": "max_mark", "message": "must be a positive integer"}]

    @pytest.mark.parametrize("field", QUESTION_FIELDS)
    def test_each_field_is_required(self, field):
        data = make_question()
        del data[field]
        assert errors_of(validate_question, data) == [{"field": field, "message": "is required"}]

    def test_empty_dict_reports_every_field(self):
        assert fields_of(validate_question, {}) == list(QUESTION_FIELDS)

    def test_no_test_cases_rejected(self):
        errors = errors_of(validate_question, make_question(test_cases=[]))
        assert errors == [
            {"field": "test_cases", "message": "must contain at least one test case"}
        ]

    @pytest.mark.parametrize("value", [None, {}, VALID_TEST_CASE, "cases", 1, (VALID_TEST_CASE,)])
    def test_test_cases_must_be_a_list(self, value):
        errors = errors_of(validate_question, make_question(test_cases=value))
        assert errors == [{"field": "test_cases", "message": "must be a list"}]

    def test_single_test_case_is_enough(self):
        validate_question(make_question(test_cases=[VALID_TEST_CASE]))

    def test_invalid_test_case_is_named_by_index(self):
        data = make_question(test_cases=[VALID_TEST_CASE, make_test_case(is_hidden="yes")])
        assert errors_of(validate_question, data) == [
            {"field": "test_cases[1].is_hidden", "message": "must be a boolean"}
        ]

    def test_test_case_that_is_not_a_dict(self):
        data = make_question(test_cases=[VALID_TEST_CASE, "not a test case", None])
        assert errors_of(validate_question, data) == [
            {"field": "test_cases[1]", "message": "must be an object"},
            {"field": "test_cases[2]", "message": "must be an object"},
        ]

    def test_missing_test_case_field_inside_question(self):
        tc = make_test_case()
        del tc["expected_stdout"]
        data = make_question(test_cases=[tc])
        assert errors_of(validate_question, data) == [
            {"field": "test_cases[0].expected_stdout", "message": "is required"}
        ]

    def test_collects_all_errors_not_just_the_first(self):
        data = {
            "title": "",
            "description": 5,
            "language": "Python",
            "max_mark": 0,
            "test_cases": [
                {"stdin": None, "expected_stdout": "x", "is_hidden": 1, "sort_order": 0},
                {"expected_stdout": 3, "is_hidden": True, "sort_order": True},
            ],
        }
        assert fields_of(validate_question, data) == [
            "title",
            "description",
            "language",
            "max_mark",
            "test_cases[0].stdin",
            "test_cases[0].is_hidden",
            "test_cases[0].sort_order",
            "test_cases[1].stdin",
            "test_cases[1].expected_stdout",
            "test_cases[1].sort_order",
        ]

    def test_unknown_fields_are_ignored(self):
        data = make_question(id=99, is_archived=True, extra="x")
        assert validate_question(data) is data

    @pytest.mark.parametrize("data", [None, [], "question", 1, [VALID_QUESTION]])
    def test_data_must_be_a_dict(self, data):
        assert errors_of(validate_question, data) == [
            {"field": "data", "message": "must be an object"}
        ]


# ---------------------------------------------------------------------------
# validate_question_update (only checks fields sent)
# ---------------------------------------------------------------------------
class TestValidateQuestionUpdate:
    @pytest.mark.parametrize(
        "data",
        [
            {"title": "New title"},
            {"description": "New description"},
            {"language": "haskell"},
            {"max_mark": 5},
            {"test_cases": [VALID_TEST_CASE]},
            {"title": "T", "language": "go", "max_mark": 1},
            make_question(),
        ],
    )
    def test_valid_partial_updates(self, data):
        assert validate_question_update(data) is data

    def test_fields_not_sent_are_not_required(self):
        # Would fail validate_question (no description/language/...), fine here.
        validate_question_update({"title": "Only the title"})

    def test_sent_fields_use_create_rules(self):
        data = {"title": "  ", "language": "Java", "max_mark": True}
        assert errors_of(validate_question_update, data) == [
            {"field": "title", "message": "must not be empty"},
            {"field": "language", "message": "must be one of: " + ", ".join(SUPPORTED_LANGUAGES)},
            {"field": "max_mark", "message": "must be a positive integer"},
        ]

    @pytest.mark.parametrize("field", ["title", "description", "language", "max_mark"])
    def test_explicit_none_is_rejected(self, field):
        # None means "unchanged" to storage; the caller should leave the field out.
        assert fields_of(validate_question_update, {field: None}) == [field]

    def test_empty_update_rejected(self):
        errors = errors_of(validate_question_update, {})
        assert [e["field"] for e in errors] == ["data"]
        assert "at least one of" in errors[0]["message"]

    def test_only_unknown_fields_rejected(self):
        # e.g. a typo such as "titel" must not silently update nothing.
        assert fields_of(validate_question_update, {"titel": "x", "id": 3}) == ["data"]

    def test_unknown_fields_ignored_when_a_real_field_is_sent(self):
        validate_question_update({"title": "T", "id": 3})

    def test_test_cases_when_sent_must_be_non_empty(self):
        assert errors_of(validate_question_update, {"test_cases": []}) == [
            {"field": "test_cases", "message": "must contain at least one test case"}
        ]

    def test_test_cases_when_sent_are_fully_validated(self):
        data = {"test_cases": [make_test_case(sort_order=-1)]}
        assert fields_of(validate_question_update, data) == ["test_cases[0].sort_order"]

    @pytest.mark.parametrize("data", [None, [], "update", 0])
    def test_data_must_be_a_dict(self, data):
        assert fields_of(validate_question_update, data) == ["data"]


# ---------------------------------------------------------------------------
# validate_test_case
# ---------------------------------------------------------------------------
class TestValidateTestCase:
    def test_valid_test_case_returns_data_unchanged(self):
        data = make_test_case()
        assert validate_test_case(data) is data
        assert data == VALID_TEST_CASE

    def test_empty_strings_are_allowed(self):
        # A program may read no input, or be expected to print nothing.
        validate_test_case(make_test_case(stdin="", expected_stdout=""))

    def test_whitespace_is_kept_as_is(self):
        data = make_test_case(stdin="  \n", expected_stdout="a\r\nb\n")
        assert validate_test_case(data) == data

    @pytest.mark.parametrize("is_hidden", [True, False])
    def test_valid_is_hidden(self, is_hidden):
        validate_test_case(make_test_case(is_hidden=is_hidden))

    @pytest.mark.parametrize("sort_order", [1, 2, 50])
    def test_valid_sort_order(self, sort_order):
        validate_test_case(make_test_case(sort_order=sort_order))

    @pytest.mark.parametrize("field", ["stdin", "expected_stdout"])
    @pytest.mark.parametrize("value", BAD_STRINGS)
    def test_stdin_and_expected_stdout_must_be_strings(self, field, value):
        assert errors_of(validate_test_case, make_test_case(**{field: value})) == [
            {"field": field, "message": "must be a string"}
        ]

    @pytest.mark.parametrize("value", BAD_BOOLS)
    def test_is_hidden_must_be_bool(self, value):
        assert errors_of(validate_test_case, make_test_case(is_hidden=value)) == [
            {"field": "is_hidden", "message": "must be a boolean"}
        ]

    @pytest.mark.parametrize("value", BAD_POSITIVE_INTS)
    def test_sort_order_must_be_positive_int(self, value):
        assert errors_of(validate_test_case, make_test_case(sort_order=value)) == [
            {"field": "sort_order", "message": "must be a positive integer"}
        ]

    @pytest.mark.parametrize("field", TEST_CASE_FIELDS)
    def test_each_field_is_required(self, field):
        data = make_test_case()
        del data[field]
        assert errors_of(validate_test_case, data) == [{"field": field, "message": "is required"}]

    def test_empty_dict_reports_every_field(self):
        assert fields_of(validate_test_case, {}) == list(TEST_CASE_FIELDS)

    @pytest.mark.parametrize("data", [None, [], "tc", 1])
    def test_data_must_be_a_dict(self, data):
        assert errors_of(validate_test_case, data) == [
            {"field": "data", "message": "must be an object"}
        ]

    def test_unknown_fields_are_ignored(self):
        validate_test_case(make_test_case(id=4, question_id=1))


# ---------------------------------------------------------------------------
# Validation + storage together
# ---------------------------------------------------------------------------
class TestWithStorage:
    def test_valid_question_can_be_stored(self, storage):
        data = validate_question(make_question())
        stored = storage.create_question(
            data["title"],
            data["description"],
            data["language"],
            data["test_cases"],
            max_mark=data["max_mark"],
        )
        assert stored["max_mark"] == 10
        assert stored["language"] == "python"
        assert [tc["is_hidden"] for tc in stored["test_cases"]] == [False, True]

    def test_stored_question_passes_validation_again(self, storage):
        # Data read back from storage (bools, ints) still satisfies the rules,
        # e.g. when a stored question is re-submitted on edit.
        data = make_question()
        stored = storage.create_question(
            data["title"], data["description"], data["language"],
            data["test_cases"], max_mark=data["max_mark"],
        )
        validate_question(stored)
        for tc in stored["test_cases"]:
            validate_test_case(tc)
