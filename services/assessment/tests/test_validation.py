import pytest

from services.assessment.validation import AssessmentValidationError, validate_max_mark, validate_test_cases_present


@pytest.mark.parametrize("ok", [1, 100])
def test_valid_max_mark(ok):
    assert validate_max_mark(ok) == ok


@pytest.mark.parametrize("bad", [0, -10, 10.5, True, None, "10"])
def test_invalid_max_mark(bad):
    with pytest.raises(AssessmentValidationError):
        validate_max_mark(bad)


def test_empty_test_cases():
    with pytest.raises(AssessmentValidationError):
        validate_test_cases_present([])