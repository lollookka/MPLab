from unittest.mock import patch

from services.assessment.service import assess_question


def test_assess_question_wires_clients():
    grading = {"question_id": 7, "language": "python", "max_mark": 10, "test_cases": []}
    expected = {"question_id": 7, "passed": 0, "total": 0}

    with patch(
        "services.assessment.service.fetch_grading",
        return_value=grading,
    ) as fetch, patch(
        "services.assessment.service.assess_submission",
        return_value=expected,
    ) as assess, patch(
        "services.assessment.service.execute_code",
    ) as execute:
        result = assess_question(7, "print('ok')")

    fetch.assert_called_once_with(7)
    assess.assert_called_once_with("print('ok')", grading, execute_fn=execute)
    assert result == expected
