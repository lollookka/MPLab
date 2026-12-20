import io
import urllib.error
from unittest.mock import patch

import pytest

from services.assessment.grading_client import (
    GradingClientError,
    GradingNotFoundError,
    fetch_grading,
)


def response(payload):
    body = io.BytesIO(payload.encode("utf-8"))
    body.__enter__ = lambda: body
    body.__exit__ = lambda *args: None
    return body


def test_http_happy_path_normalizes_and_preserves_hidden(monkeypatch):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "http")
    monkeypatch.setenv("MPLAB_LECTURER_URL", "http://lecturer.example///")
    raw = (
        '{"id":7,"language":"python","test_cases":[{"id":70,"stdin":"1","expected_stdout":"2","is_hidden":true,"sort_order":1}]}'
    )
    with patch("services.assessment.grading_client.urllib.request.urlopen", return_value=response(raw)) as urlopen:
        grading = fetch_grading(7)
    assert grading["question_id"] == 7
    assert grading["max_mark"] == 10
    assert grading["test_cases"][0]["is_hidden"] is True
    assert urlopen.call_args.args[0].full_url == "http://lecturer.example/api/questions/7/grading"


@pytest.mark.parametrize("raw_mark", [None])
def test_http_missing_and_none_mark_use_default(monkeypatch, raw_mark):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "http")
    monkeypatch.setenv("MPLAB_DEFAULT_MAX_MARK", "25")
    payload = '{"question_id":3,"language":"go","test_cases":[]}'
    if raw_mark is None:
        payload = '{"question_id":3,"language":"go","max_mark":null,"test_cases":[]}'
    with patch("services.assessment.grading_client.urllib.request.urlopen", return_value=response(payload)):
        grading = fetch_grading(3)
    assert grading["max_mark"] == 25


def test_http_preserves_invalid_non_none_mark(monkeypatch):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "http")
    for bad in (0, 10.5):
        payload = '{"question_id":3,"language":"python","max_mark":%s,"test_cases":[]}' % (
            "0" if bad == 0 else "10.5"
        )
        with patch("services.assessment.grading_client.urllib.request.urlopen", return_value=response(payload)):
            grading = fetch_grading(3)
        assert grading["max_mark"] == bad


@pytest.mark.parametrize("bad", ["0", "-1", "10.5", "abc", ""])
def test_invalid_default_mark(monkeypatch, bad):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "http")
    monkeypatch.setenv("MPLAB_DEFAULT_MAX_MARK", bad)
    payload = '{"question_id":1,"language":"python","test_cases":[]}'
    with patch("services.assessment.grading_client.urllib.request.urlopen", return_value=response(payload)):
        with pytest.raises(ValueError):
            fetch_grading(1)


def http_error(code):
    return urllib.error.HTTPError(
        "http://lecturer.example/grading",
        code,
        "error",
        {},
        io.BytesIO(b"{}"),
    )


def test_http_404_500_network_invalid_json(monkeypatch):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "http")
    with patch("services.assessment.grading_client.urllib.request.urlopen", side_effect=http_error(404)):
        with pytest.raises(GradingNotFoundError) as info:
            fetch_grading(8)
    assert info.value.question_id == 8

    with patch("services.assessment.grading_client.urllib.request.urlopen", side_effect=http_error(500)):
        with pytest.raises(GradingClientError) as info:
            fetch_grading(8)
    assert info.value.status_code == 500

    with patch("services.assessment.grading_client.urllib.request.urlopen", side_effect=urllib.error.URLError("offline")):
        with pytest.raises(GradingClientError):
            fetch_grading(8)
    with patch("services.assessment.grading_client.urllib.request.urlopen", side_effect=TimeoutError()):
        with pytest.raises(GradingClientError):
            fetch_grading(8)
    with patch("services.assessment.grading_client.urllib.request.urlopen", return_value=response("not json")):
        with pytest.raises(GradingClientError):
            fetch_grading(8)


def test_storage_mode(monkeypatch):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "storage")
    monkeypatch.setenv("MPLAB_DEFAULT_MAX_MARK", "20")
    fake = type("FakeStorage", (), {
        "get_question": lambda self, qid, include_test_cases, include_hidden: {
            "id": qid,
            "language": "python",
            "test_cases": [{"id": 1, "is_hidden": True, "stdin": "", "expected_stdout": "1", "sort_order": 1}],
        }
    })
    with patch("services.lecturer.question_storage.QuestionStorage", fake):
        grading = fetch_grading(5)
    assert grading["question_id"] == 5
    assert grading["max_mark"] == 20
    assert grading["test_cases"][0]["is_hidden"] is True


def test_storage_not_found(monkeypatch):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "storage")
    from services.lecturer.question_storage import QuestionNotFoundError

    def get_question(*args, **kwargs):
        raise QuestionNotFoundError(12)

    fake = type("FakeStorage", (), {"get_question": get_question})
    with patch("services.lecturer.question_storage.QuestionStorage", fake):
        with pytest.raises(GradingNotFoundError) as info:
            fetch_grading(12)
    assert info.value.question_id == 12


def test_invalid_grading_mode(monkeypatch):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "invalid")
    with pytest.raises(ValueError):
        fetch_grading(1)
