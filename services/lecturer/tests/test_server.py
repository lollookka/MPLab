"""Tests for the Lecturer Question Management HTTP API (server.py).

Each test runs a real server on 127.0.0.1, port 0 (a free port), backed by a
temporary SQLite database, and talks to it over HTTP with http.client.
"""

import http.client
import json
import threading

import pytest

from services.assessment import grading_client
from services.lecturer import question_service
from services.lecturer import server as lecturer_server
from services.lecturer.question_storage import StorageError
from services.lecturer.server import DELETE_MESSAGE, MAX_BODY_BYTES, make_server

HIDDEN_IN = "HIDDEN_IN_7f3a"
HIDDEN_OUT = "HIDDEN_OUT_9c1e"


# ---------------------------------------------------------
# Fixtures and helpers
# ---------------------------------------------------------

@pytest.fixture
def server(storage):
    srv = make_server(port=0, storage=storage)
    thread = threading.Thread(target=srv.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True)
    thread.start()
    yield srv
    srv.shutdown()
    srv.server_close()
    thread.join(timeout=5)


class Response:
    def __init__(self, status, headers, raw):
        self.status = status
        self.headers = headers
        self.raw = raw
        self.text = raw.decode("utf-8")

    def json(self):
        return json.loads(self.text)


def send(server, method, path, body=None, *, raw=None, headers=None):
    """Send one request. ``body`` is JSON-encoded; ``raw`` is sent as is."""
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    try:
        all_headers = {"Content-Type": "application/json"}
        all_headers.update(headers or {})
        data = raw if raw is not None else (None if body is None else json.dumps(body).encode())
        conn.request(method, path, body=data, headers=all_headers)
        resp = conn.getresponse()
        return Response(resp.status, resp.headers, resp.read())
    finally:
        conn.close()


def question_payload(**overrides):
    payload = {
        "title": "Add Two Numbers",
        "description": "Read two integers and print their sum.",
        "language": "python",
        "max_mark": 7,
        "test_cases": [
            {"stdin": "5 10", "expected_stdout": "15", "is_hidden": False, "sort_order": 1},
            {"stdin": HIDDEN_IN, "expected_stdout": HIDDEN_OUT, "is_hidden": True, "sort_order": 2},
        ],
    }
    payload.update(overrides)
    return payload


@pytest.fixture
def question(server):
    resp = send(server, "POST", "/api/questions", question_payload())
    assert resp.status == 201
    return resp.json()


def cors(resp):
    return resp.headers.get("Access-Control-Allow-Origin")


# ---------------------------------------------------------
# Server setup
# ---------------------------------------------------------

def test_listens_on_localhost_only(server):
    assert server.server_address[0] == "127.0.0.1"
    assert lecturer_server.HOST == "127.0.0.1"


def test_default_port_is_8002(monkeypatch):
    monkeypatch.delenv("MPLAB_LECTURER_PORT", raising=False)
    assert lecturer_server.DEFAULT_PORT == 8002
    assert lecturer_server._port_from_env() == 8002


def test_port_from_environment(monkeypatch):
    monkeypatch.setenv("MPLAB_LECTURER_PORT", "9123")
    assert lecturer_server._port_from_env() == 9123


@pytest.mark.parametrize("value", ["abc", "0", "-1", "65536", "80.5"])
def test_invalid_port_environment(monkeypatch, value):
    monkeypatch.setenv("MPLAB_LECTURER_PORT", value)
    with pytest.raises(SystemExit):
        lecturer_server._port_from_env()


# ---------------------------------------------------------
# GET /api/questions
# ---------------------------------------------------------

def test_list_questions_empty(server):
    resp = send(server, "GET", "/api/questions")

    assert resp.status == 200
    assert resp.json() == []


def test_list_questions_is_plain_list_with_count(server, question):
    resp = send(server, "GET", "/api/questions")

    assert resp.status == 200
    assert resp.headers["Content-Type"].startswith("application/json")
    body = resp.json()
    assert isinstance(body, list)
    assert [q["id"] for q in body] == [question["id"]]
    assert body[0]["test_case_count"] == 2
    assert "test_cases" not in body[0]
    assert HIDDEN_IN not in resp.text and HIDDEN_OUT not in resp.text


def test_list_excludes_archived_by_default(server, question):
    send(server, "POST", f"/api/questions/{question['id']}/archive")

    assert send(server, "GET", "/api/questions").json() == []


def test_list_include_archived(server, question):
    send(server, "POST", f"/api/questions/{question['id']}/archive")

    body = send(server, "GET", "/api/questions?include_archived=true").json()

    assert [q["id"] for q in body] == [question["id"]]
    assert body[0]["is_archived"] is True


@pytest.mark.parametrize("query", ["include_archived=1", "include_archived=TRUE", "include_archived=false"])
def test_list_include_archived_needs_exact_true(server, question, query):
    send(server, "POST", f"/api/questions/{question['id']}/archive")

    assert send(server, "GET", f"/api/questions?{query}").json() == []


# ---------------------------------------------------------
# POST /api/questions
# ---------------------------------------------------------

def test_create_question(server):
    resp = send(server, "POST", "/api/questions", question_payload())

    assert resp.status == 201
    created = resp.json()
    assert created["id"] > 0
    assert created["title"] == "Add Two Numbers"
    assert created["max_mark"] == 7
    assert created["is_archived"] is False
    assert len(created["test_cases"]) == 2
    assert resp.headers["Location"] == f"/api/questions/{created['id']}"


def test_create_ignores_unknown_fields_like_the_frontend_sends(server):
    payload = question_payload(id=None, is_archived=True)

    resp = send(server, "POST", "/api/questions", payload)

    assert resp.status == 201
    assert resp.json()["is_archived"] is False


def test_create_validation_error(server):
    payload = question_payload(language="Python", max_mark=0)
    payload["test_cases"][0]["is_hidden"] = "no"

    resp = send(server, "POST", "/api/questions", payload)

    assert resp.status == 400
    body = resp.json()
    assert body["message"] == "Validation failed"
    fields = {error["field"] for error in body["errors"]}
    assert fields == {"language", "max_mark", "test_cases[0].is_hidden"}
    assert all(set(error) == {"field", "message"} for error in body["errors"])
    assert send(server, "GET", "/api/questions").json() == []


def test_create_missing_fields(server):
    resp = send(server, "POST", "/api/questions", {})

    assert resp.status == 400
    fields = {error["field"] for error in resp.json()["errors"]}
    assert fields == {"title", "description", "language", "max_mark", "test_cases"}


@pytest.mark.parametrize(
    "raw",
    [b"", b"{not json", b'{"title": "x"', b"\xff\xfe\x00", b"{\"a\": 1}}"],
)
def test_create_invalid_json(server, raw):
    resp = send(server, "POST", "/api/questions", raw=raw)

    assert resp.status == 400
    assert resp.json() == {"message": "Request body must be valid JSON"}


@pytest.mark.parametrize("body", [[], [question_payload()], "text", 5, None])
def test_create_body_not_an_object(server, body):
    resp = send(server, "POST", "/api/questions", raw=json.dumps(body).encode())

    assert resp.status == 400
    assert resp.json() == {"message": "Request body must be a JSON object"}


def test_create_database_error_is_500_without_details(server, monkeypatch, capsys):
    def fail(*args, **kwargs):
        raise StorageError("secret-db-detail at /srv/mplab.db")

    monkeypatch.setattr(server.storage, "create_question", fail)

    resp = send(server, "POST", "/api/questions", question_payload())

    assert resp.status == 500
    assert resp.json() == {"message": "Internal server error"}
    assert "secret" not in resp.text
    assert cors(resp) == "*"
    assert "secret-db-detail" in capsys.readouterr().err


def test_huge_max_mark_is_500_without_details(server, capsys):
    resp = send(server, "POST", "/api/questions", question_payload(max_mark=2**63))

    assert resp.status == 500
    assert resp.json() == {"message": "Internal server error"}
    assert "SQLite" not in resp.text
    assert "too large" in capsys.readouterr().err


def test_unexpected_error_is_500_without_details(server, monkeypatch, capsys):
    def boom(*args, **kwargs):
        raise RuntimeError("unexpected-internal-detail")

    monkeypatch.setattr(question_service, "create_question", boom)

    resp = send(server, "POST", "/api/questions", question_payload())

    assert resp.status == 500
    assert resp.json() == {"message": "Internal server error"}
    assert "unexpected-internal-detail" in capsys.readouterr().err


# ---------------------------------------------------------
# GET /api/questions/{id}
# ---------------------------------------------------------

def test_get_question_student_view(server, question):
    resp = send(server, "GET", f"/api/questions/{question['id']}")

    assert resp.status == 200
    body = resp.json()
    assert body["id"] == question["id"]
    assert body["hidden_test_count"] == 1
    assert [(t["stdin"], t["expected_stdout"]) for t in body["test_cases"]] == [("5 10", "15")]


def test_default_get_never_contains_hidden_data(server, question):
    resp = send(server, "GET", f"/api/questions/{question['id']}")

    hidden_id = question["test_cases"][1]["id"]
    assert HIDDEN_IN not in resp.text
    assert HIDDEN_OUT not in resp.text
    assert all(t["id"] != hidden_id for t in resp.json()["test_cases"])
    assert all(t["is_hidden"] is False for t in resp.json()["test_cases"])


@pytest.mark.parametrize(
    "query",
    [
        "include_hidden=1",
        "include_hidden=TRUE",
        "include_hidden=True",
        "include_hidden=yes",
        "include_hidden=",
        "include_hidden",
        "include_hidden=false",
        "include_hidden=true&include_hidden=true",
        "include_hidden=false&include_hidden=true",
        "Include_Hidden=true",
    ],
)
def test_only_exact_include_hidden_true_shows_hidden(server, question, query):
    resp = send(server, "GET", f"/api/questions/{question['id']}?{query}")

    assert resp.status == 200
    assert HIDDEN_IN not in resp.text and HIDDEN_OUT not in resp.text
    assert "hidden_test_count" in resp.json()


def test_get_question_lecturer_view(server, question):
    resp = send(server, "GET", f"/api/questions/{question['id']}?include_hidden=true")

    assert resp.status == 200
    body = resp.json()
    assert "hidden_test_count" not in body
    assert [(t["stdin"], t["expected_stdout"], t["is_hidden"]) for t in body["test_cases"]] == [
        ("5 10", "15", False),
        (HIDDEN_IN, HIDDEN_OUT, True),
    ]


def test_get_archived_question_still_works(server, question):
    send(server, "POST", f"/api/questions/{question['id']}/archive")

    resp = send(server, "GET", f"/api/questions/{question['id']}")

    assert resp.status == 200
    assert resp.json()["is_archived"] is True


# ---------------------------------------------------------
# PUT /api/questions/{id}
# ---------------------------------------------------------

def test_update_question(server, question):
    resp = send(
        server,
        "PUT",
        f"/api/questions/{question['id']}",
        {"title": "Sum", "max_mark": 9},
    )

    assert resp.status == 200
    body = resp.json()
    assert body["id"] == question["id"]
    assert body["title"] == "Sum"
    assert body["max_mark"] == 9
    lecturer = send(server, "GET", f"/api/questions/{question['id']}?include_hidden=true").json()
    assert len(lecturer["test_cases"]) == 2


def test_update_frontend_payload_replaces_test_cases(server, question):
    # Shape sent by Group 3's saveQuestion(): ids and is_archived included.
    old_ids = [t["id"] for t in question["test_cases"]]
    payload = {
        "id": question["id"],
        "title": "Add Two Numbers",
        "description": "Updated description.",
        "language": "python",
        "max_mark": 7,
        "is_archived": True,
        "test_cases": [
            {"id": old_ids[0], "stdin": "1 1", "expected_stdout": "2", "is_hidden": False, "sort_order": 1},
        ],
    }

    resp = send(server, "PUT", f"/api/questions/{question['id']}", payload)

    assert resp.status == 200
    assert resp.json()["is_archived"] is False  # PUT does not archive
    lecturer = send(server, "GET", f"/api/questions/{question['id']}?include_hidden=true").json()
    assert [(t["stdin"], t["expected_stdout"]) for t in lecturer["test_cases"]] == [("1 1", "2")]
    assert lecturer["test_cases"][0]["id"] not in old_ids


def test_update_validation_error(server, question):
    resp = send(server, "PUT", f"/api/questions/{question['id']}", {"title": "  ", "test_cases": []})

    assert resp.status == 400
    fields = {error["field"] for error in resp.json()["errors"]}
    assert fields == {"title", "test_cases"}
    assert send(server, "GET", f"/api/questions/{question['id']}").json()["title"] == "Add Two Numbers"


def test_update_with_no_known_field(server, question):
    resp = send(server, "PUT", f"/api/questions/{question['id']}", {"unknown": 1})

    assert resp.status == 400
    assert resp.json()["errors"][0]["field"] == "data"


def test_update_invalid_json(server, question):
    resp = send(server, "PUT", f"/api/questions/{question['id']}", raw=b"{oops")

    assert resp.status == 400
    assert resp.json() == {"message": "Request body must be valid JSON"}


def test_update_body_not_an_object(server, question):
    resp = send(server, "PUT", f"/api/questions/{question['id']}", raw=b"[1, 2]")

    assert resp.status == 400
    assert resp.json() == {"message": "Request body must be a JSON object"}


def test_update_unknown_question(server):
    resp = send(server, "PUT", "/api/questions/999", {"title": "x"})

    assert resp.status == 404
    assert resp.json() == {"message": "Question 999 not found"}


# ---------------------------------------------------------
# POST /api/questions/{id}/archive and /unarchive
# ---------------------------------------------------------

def test_archive_without_body(server, question):
    resp = send(server, "POST", f"/api/questions/{question['id']}/archive")

    assert resp.status == 200
    assert resp.json()["id"] == question["id"]
    assert resp.json()["is_archived"] is True


def test_archive_ignores_body(server, question):
    resp = send(server, "POST", f"/api/questions/{question['id']}/archive", raw=b"not json")

    assert resp.status == 200
    assert resp.json()["is_archived"] is True


def test_unarchive(server, question):
    send(server, "POST", f"/api/questions/{question['id']}/archive")

    resp = send(server, "POST", f"/api/questions/{question['id']}/unarchive")

    assert resp.status == 200
    assert resp.json()["is_archived"] is False
    assert [q["id"] for q in send(server, "GET", "/api/questions").json()] == [question["id"]]


@pytest.mark.parametrize("action", ["archive", "unarchive"])
def test_archive_unknown_question(server, action):
    resp = send(server, "POST", f"/api/questions/999/{action}")

    assert resp.status == 404
    assert resp.json() == {"message": "Question 999 not found"}


# ---------------------------------------------------------
# GET /api/questions/{id}/grading
# ---------------------------------------------------------

def test_grading(server, question):
    resp = send(server, "GET", f"/api/questions/{question['id']}/grading")

    assert resp.status == 200
    body = resp.json()
    assert set(body) == {"question_id", "language", "max_mark", "test_cases"}
    assert body["question_id"] == question["id"]
    assert body["language"] == "python"
    assert body["max_mark"] == 7
    assert [t["expected_stdout"] for t in body["test_cases"]] == ["15", HIDDEN_OUT]


def test_grading_for_archived_question(server, question):
    send(server, "POST", f"/api/questions/{question['id']}/archive")

    resp = send(server, "GET", f"/api/questions/{question['id']}/grading")

    assert resp.status == 200
    assert len(resp.json()["test_cases"]) == 2


def test_grading_unknown_question(server):
    resp = send(server, "GET", "/api/questions/999/grading")

    assert resp.status == 404
    assert resp.json() == {"message": "Question 999 not found"}


def test_group5_fetch_grading_over_http(server, question, monkeypatch):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "http")
    monkeypatch.setenv("MPLAB_LECTURER_URL", f"http://127.0.0.1:{server.server_port}")

    grading = grading_client.fetch_grading(question["id"])

    assert grading["question_id"] == question["id"]
    assert grading["language"] == "python"
    assert grading["max_mark"] == 7
    assert [(t["stdin"], t["expected_stdout"], t["is_hidden"]) for t in grading["test_cases"]] == [
        ("5 10", "15", False),
        (HIDDEN_IN, HIDDEN_OUT, True),
    ]


def test_group5_fetch_grading_unknown_question(server, monkeypatch):
    monkeypatch.setenv("MPLAB_GRADING_MODE", "http")
    monkeypatch.setenv("MPLAB_LECTURER_URL", f"http://127.0.0.1:{server.server_port}")

    with pytest.raises(grading_client.GradingNotFoundError):
        grading_client.fetch_grading(999)


# ---------------------------------------------------------
# Not found and invalid IDs
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "method, path",
    [
        ("GET", "/api/questions/999"),
        ("GET", "/api/questions/999?include_hidden=true"),
        ("PUT", "/api/questions/999"),
        ("POST", "/api/questions/999/archive"),
        ("POST", "/api/questions/999/unarchive"),
        ("GET", "/api/questions/999/grading"),
    ],
)
def test_unknown_question_is_404(server, method, path):
    resp = send(server, method, path, {"title": "x"} if method == "PUT" else None)

    assert resp.status == 404
    assert resp.json() == {"message": "Question 999 not found"}


@pytest.mark.parametrize(
    "path",
    ["/", "/api", "/api/questions/", "/api/question", "/api/questions/1/", "/api/questions/1/other",
     "/api/questions/1/grading/extra", "/api/questionsx"],
)
def test_unknown_route_is_404(server, path):
    resp = send(server, "GET", path)

    assert resp.status == 404
    assert resp.json() == {"message": "Not found"}


@pytest.mark.parametrize("raw_id", ["abc", "0", "-1", "1.5", "01", "%31", "1e3", "99999999999999999999", "9223372036854775808"])
@pytest.mark.parametrize(
    "method, template",
    [
        ("GET", "/api/questions/{}"),
        ("PUT", "/api/questions/{}"),
        ("POST", "/api/questions/{}/archive"),
        ("POST", "/api/questions/{}/unarchive"),
        ("GET", "/api/questions/{}/grading"),
    ],
)
def test_invalid_id_is_400(server, method, template, raw_id):
    resp = send(server, method, template.format(raw_id), {"title": "x"} if method == "PUT" else None)

    assert resp.status == 400
    assert resp.json() == {"message": "Invalid question ID"}


def test_largest_sqlite_id_is_404_not_400(server):
    resp = send(server, "GET", "/api/questions/9223372036854775807")

    assert resp.status == 404


# ---------------------------------------------------------
# Methods
# ---------------------------------------------------------

def test_delete_question_is_405(server, question):
    resp = send(server, "DELETE", f"/api/questions/{question['id']}")

    assert resp.status == 405
    assert resp.json() == {"message": DELETE_MESSAGE}
    assert DELETE_MESSAGE == "Permanent deletion is not available. Archive the question instead."
    assert "DELETE" not in resp.headers["Allow"]
    assert send(server, "GET", f"/api/questions/{question['id']}").status == 200


def test_delete_unknown_question_is_still_405(server):
    resp = send(server, "DELETE", "/api/questions/999")

    assert resp.status == 405
    assert resp.json() == {"message": DELETE_MESSAGE}


@pytest.mark.parametrize(
    "method, path, allow",
    [
        ("PUT", "/api/questions", "GET, POST, OPTIONS"),
        ("DELETE", "/api/questions", "GET, POST, OPTIONS"),
        ("PATCH", "/api/questions/1", "GET, PUT, OPTIONS"),
        ("POST", "/api/questions/1", "GET, PUT, OPTIONS"),
        ("GET", "/api/questions/1/archive", "POST, OPTIONS"),
        ("PUT", "/api/questions/1/unarchive", "POST, OPTIONS"),
        ("POST", "/api/questions/1/grading", "GET, OPTIONS"),
    ],
)
def test_wrong_method_is_405(server, method, path, allow):
    resp = send(server, method, path)

    assert resp.status == 405
    assert resp.json() == {"message": f"Method {method} is not allowed"}
    assert resp.headers["Allow"] == allow


def test_unknown_method_is_405_json(server):
    resp = send(server, "FOO", "/api/questions")

    assert resp.status == 405
    assert resp.json() == {"message": "Method Not Allowed"}
    assert cors(resp) == "*"


def test_head_is_405_without_body(server):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    try:
        conn.request("HEAD", "/api/questions")
        resp = conn.getresponse()
        assert resp.status == 405
        assert resp.read() == b""
    finally:
        conn.close()


# ---------------------------------------------------------
# Request body size and framing
# ---------------------------------------------------------

def test_body_over_1mb_is_413(server):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    try:
        conn.putrequest("POST", "/api/questions")
        conn.putheader("Content-Type", "application/json")
        conn.putheader("Content-Length", str(MAX_BODY_BYTES + 1))
        conn.endheaders()
        resp = conn.getresponse()
        status, headers, body = resp.status, resp.headers, resp.read()
    finally:
        conn.close()

    assert status == 413
    assert json.loads(body) == {"message": "Request body is larger than 1 MB"}
    assert headers["Access-Control-Allow-Origin"] == "*"


def test_body_of_exactly_1mb_is_accepted(server):
    payload = question_payload(description="")
    size_without_padding = len(json.dumps(payload).encode())
    payload["description"] = "d" * (MAX_BODY_BYTES - size_without_padding)
    raw = json.dumps(payload).encode()
    assert len(raw) == MAX_BODY_BYTES

    resp = send(server, "POST", "/api/questions", raw=raw)

    assert resp.status == 201


@pytest.mark.parametrize("value", ["abc", "-1", "1.5"])
def test_invalid_content_length_is_400(server, value):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    try:
        conn.putrequest("POST", "/api/questions")
        conn.putheader("Content-Length", value)
        conn.endheaders()
        resp = conn.getresponse()
        status, body = resp.status, resp.read()
    finally:
        conn.close()

    assert status == 400
    assert json.loads(body) == {"message": "Invalid Content-Length header"}


def test_chunked_body_is_400(server):
    conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    try:
        conn.request("POST", "/api/questions", body=iter([b"{}"]), encode_chunked=True,
                     headers={"Transfer-Encoding": "chunked"})
        resp = conn.getresponse()
        status, body = resp.status, resp.read()
    finally:
        conn.close()

    assert status == 400
    assert json.loads(body) == {"message": "Request body must be sent with Content-Length"}


# ---------------------------------------------------------
# CORS
# ---------------------------------------------------------

@pytest.mark.parametrize(
    "path",
    ["/api/questions", "/api/questions/1", "/api/questions/1/archive", "/api/questions/1/unarchive"],
)
def test_options_preflight(server, path):
    resp = send(
        server,
        "OPTIONS",
        path,
        headers={
            "Origin": "http://example.test",
            "Access-Control-Request-Method": "PUT",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert resp.status == 204
    assert resp.raw == b""
    assert cors(resp) == "*"
    assert resp.headers["Access-Control-Allow-Methods"] == "GET, POST, PUT, OPTIONS"
    assert resp.headers["Access-Control-Allow-Headers"] == "Content-Type"


def test_options_unknown_route_is_404(server):
    resp = send(server, "OPTIONS", "/api/nothing")

    assert resp.status == 404


def test_cors_on_success_and_error_responses(server, question):
    qid = question["id"]
    responses = [
        send(server, "GET", "/api/questions"),
        send(server, "POST", "/api/questions", question_payload()),
        send(server, "GET", f"/api/questions/{qid}"),
        send(server, "GET", f"/api/questions/{qid}?include_hidden=true"),
        send(server, "PUT", f"/api/questions/{qid}", {"title": "x"}),
        send(server, "POST", f"/api/questions/{qid}/archive"),
        send(server, "POST", f"/api/questions/{qid}/unarchive"),
        send(server, "POST", "/api/questions", {}),            # 400 validation
        send(server, "POST", "/api/questions", raw=b"{"),      # 400 invalid JSON
        send(server, "GET", "/api/questions/abc"),             # 400 invalid ID
        send(server, "GET", "/api/questions/999"),             # 404 unknown question
        send(server, "GET", "/api/unknown"),                   # 404 unknown route
        send(server, "DELETE", f"/api/questions/{qid}"),       # 405
    ]

    assert [cors(resp) for resp in responses] == ["*"] * len(responses)


def test_no_cors_on_grading(server, question):
    qid = question["id"]
    responses = [
        send(server, "GET", f"/api/questions/{qid}/grading"),       # 200
        send(server, "GET", "/api/questions/999/grading"),          # 404
        send(server, "GET", "/api/questions/abc/grading"),          # 400
        send(server, "POST", f"/api/questions/{qid}/grading"),      # 405
        send(server, "OPTIONS", f"/api/questions/{qid}/grading"),   # 204
    ]

    assert [resp.status for resp in responses] == [200, 404, 400, 405, 204]
    for resp in responses:
        assert "Access-Control-Allow-Origin" not in resp.headers
        assert "Access-Control-Allow-Methods" not in resp.headers


# ---------------------------------------------------------
# Response details
# ---------------------------------------------------------

def test_responses_are_not_cached_and_hide_python_version(server, question):
    resp = send(server, "GET", f"/api/questions/{question['id']}?include_hidden=true")

    assert resp.headers["Cache-Control"] == "no-store"
    assert resp.headers["X-Content-Type-Options"] == "nosniff"
    assert "Python" not in resp.headers["Server"]


def test_error_bodies_have_errors_only_for_validation(server, question):
    not_validation = [
        send(server, "POST", "/api/questions", raw=b"{"),
        send(server, "GET", "/api/questions/abc"),
        send(server, "GET", "/api/questions/999"),
        send(server, "DELETE", f"/api/questions/{question['id']}"),
    ]
    validation = send(server, "POST", "/api/questions", {})

    for resp in not_validation:
        assert set(resp.json()) == {"message"}
    assert set(validation.json()) == {"message", "errors"}
