import io
import urllib.error
from unittest.mock import patch

import pytest

from services.assessment.execute_client import (
    ControllerBusyError,
    ExecuteClientError,
    execute_code,
)


def response(payload, status=200):
    body = io.BytesIO(payload if isinstance(payload, bytes) else payload.encode("utf-8"))
    body.status = status
    body.getcode = lambda: status
    body.__enter__ = lambda: body
    body.__exit__ = lambda *args: None
    return body


def test_success_exact_request_and_stdin_none(monkeypatch):
    seen = {}

    def urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["body"] = request.data.decode("utf-8")
        seen["method"] = request.get_method()
        seen["content_type"] = request.get_header("Content-type")
        seen["timeout"] = timeout
        return response('{"status":"success","stdout":"ok","stderr":"","exit_code":0,"execution_time_ms":1}')

    monkeypatch.setenv("MPLAB_CONTROLLER_URL", "http://controller.example///")
    monkeypatch.setenv("MPLAB_EXECUTE_TIMEOUT_SECONDS", "65")
    with patch("services.assessment.execute_client.urllib.request.urlopen", side_effect=urlopen):
        result = execute_code("python", "print('ok')", None)

    assert result["status"] == "success"
    assert seen["url"] == "http://controller.example/api/execute"
    assert seen["body"] == '{"language": "python", "source_code": "print(\'ok\')", "stdin": ""}'
    assert seen["method"] == "POST"
    assert seen["content_type"] == "application/json"
    assert seen["timeout"] == 65.0


def test_unsupported_language_returned_normally(monkeypatch):
    payload = '{"status":"unsupported_language","stdout":"","stderr":"Unsupported","exit_code":null,"execution_time_ms":null}'
    monkeypatch.setenv("MPLAB_EXECUTE_TIMEOUT_SECONDS", "65")
    with patch("services.assessment.execute_client.urllib.request.urlopen", return_value=response(payload)):
        result = execute_code("rust", "")
    assert result["status"] == "unsupported_language"


def test_default_url_and_timeout_enforcement(monkeypatch):
    monkeypatch.delenv("MPLAB_CONTROLLER_URL", raising=False)
    monkeypatch.delenv("MPLAB_EXECUTE_TIMEOUT_SECONDS", raising=False)
    with patch("services.assessment.execute_client.MPLAB_CONTROLLER_URL", "http://127.0.0.1:8000"):
        pass

    monkeypatch.setenv("MPLAB_EXECUTE_TIMEOUT_SECONDS", "64")
    with pytest.raises(ValueError):
        execute_code("python", "")
    monkeypatch.setenv("MPLAB_EXECUTE_TIMEOUT_SECONDS", "invalid")
    with pytest.raises(ValueError):
        execute_code("python", "")


def http_error(code, payload):
    return urllib.error.HTTPError(
        "http://controller.example/api/execute",
        code,
        "error",
        {},
        io.BytesIO(payload.encode("utf-8")),
    )


def test_http_503_retries_once_and_succeeds(monkeypatch):
    payload = '{"status":"success","stdout":"42","stderr":"","exit_code":0,"execution_time_ms":1}'
    monkeypatch.setenv("MPLAB_EXECUTE_TIMEOUT_SECONDS", "65")
    with patch(
        "services.assessment.execute_client.urllib.request.urlopen",
        side_effect=[http_error(503, '{"stderr":"MPLab is busy, try again."}'), response(payload)],
    ) as urlopen, patch("services.assessment.execute_client.time.sleep") as sleep:
        result = execute_code("python", "")
    assert result["stdout"] == "42"
    assert urlopen.call_count == 2
    sleep.assert_called_once()


def test_http_503_twice_raises_busy(monkeypatch):
    monkeypatch.setenv("MPLAB_EXECUTE_TIMEOUT_SECONDS", "65")
    busy = http_error(503, '{"stderr":"MPLab is busy, try again."}')
    with patch(
        "services.assessment.execute_client.urllib.request.urlopen",
        side_effect=[busy, busy],
    ), patch("services.assessment.execute_client.time.sleep"):
        with pytest.raises(ControllerBusyError) as info:
            execute_code("python", "")
    assert info.value.status_code == 503
    assert info.value.stderr == "MPLab is busy, try again."


@pytest.mark.parametrize("code", [400, 413, 500])
def test_http_error_json_has_status_and_stderr(monkeypatch, code):
    monkeypatch.setenv("MPLAB_EXECUTE_TIMEOUT_SECONDS", "65")
    with patch(
        "services.assessment.execute_client.urllib.request.urlopen",
        side_effect=http_error(code, '{"status":"internal_error","stdout":"","stderr":"bad request","exit_code":null,"execution_time_ms":null}'),
    ):
        with pytest.raises(ExecuteClientError) as info:
            execute_code("python", "")
    assert info.value.status_code == code
    assert info.value.stderr == "bad request"


def test_urlerror_timeout_and_invalid_json(monkeypatch):
    monkeypatch.setenv("MPLAB_EXECUTE_TIMEOUT_SECONDS", "65")
    with patch(
        "services.assessment.execute_client.urllib.request.urlopen",
        side_effect=urllib.error.URLError("offline"),
    ):
        with pytest.raises(ExecuteClientError):
            execute_code("python", "")
    with patch(
        "services.assessment.execute_client.urllib.request.urlopen",
        side_effect=TimeoutError(),
    ):
        with pytest.raises(ExecuteClientError):
            execute_code("python", "")
    with patch(
        "services.assessment.execute_client.urllib.request.urlopen",
        return_value=response("not json"),
    ):
        with pytest.raises(ExecuteClientError):
            execute_code("python", "")
