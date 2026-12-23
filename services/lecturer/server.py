"""HTTP API for Lecturer Question Management (Group 4).

Standard library only. Run from the repository root::

    python -m services.lecturer.server

Listens on 127.0.0.1 only, on port ``MPLAB_LECTURER_PORT`` (default 8002,
the port Group 5's grading client uses). The database is chosen by
``QuestionStorage`` (``MPLAB_DB``, then ``MPLAB_LECTURER_DB``, then the
default file).

Handlers only parse the request, call ``question_service`` or
``question_queries`` and return JSON. Validation rules and SQL live in those
modules, not here.

Routes
------
GET     /api/questions                      200 list (?include_archived=true)
POST    /api/questions                      201 created question
GET     /api/questions/{id}                 200 student view
                                            (?include_hidden=true: lecturer view)
PUT     /api/questions/{id}                 200 updated question
POST    /api/questions/{id}/archive         200 updated question (no body)
POST    /api/questions/{id}/unarchive       200 updated question (no body)
GET     /api/questions/{id}/grading         200 grading data (Group 5 only)
OPTIONS any route above                     204 CORS preflight
DELETE  /api/questions/{id}                 405 permanent deletion not available

Errors are JSON: ``{"message": ...}``, plus ``"errors": [{"field",
"message"}]`` for validation errors only. 500 responses carry a generic
message; the details are logged to stderr.

CORS: ``Access-Control-Allow-Origin: *`` on every response except the
grading route, which must only be reachable from the same machine (nginx
must block it from outside).
"""

from __future__ import annotations

import json
import os
import re
import sys
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qs, urlsplit

from services.lecturer import question_queries, question_service
from services.lecturer.question_service import QuestionServiceNotFoundError
from services.lecturer.question_storage import NotFoundError, QuestionStorage
from services.lecturer.question_validation import ValidationError

__all__ = [
    "HOST",
    "PORT_ENV_VAR",
    "DEFAULT_PORT",
    "MAX_BODY_BYTES",
    "DELETE_MESSAGE",
    "LecturerServer",
    "LecturerRequestHandler",
    "make_server",
    "main",
]

HOST = "127.0.0.1"
PORT_ENV_VAR = "MPLAB_LECTURER_PORT"
DEFAULT_PORT = 8002
MAX_BODY_BYTES = 1024 * 1024  # 1 MB, same as nginx client_max_body_size 1m

DELETE_MESSAGE = "Permanent deletion is not available. Archive the question instead."
INTERNAL_ERROR_MESSAGE = "Internal server error"

# Largest ID SQLite can store; a bigger one cannot exist.
_MAX_ID = 2**63 - 1
_ID_PATTERN = re.compile(r"[1-9][0-9]{0,18}")
_CONTENT_LENGTH_PATTERN = re.compile(r"[0-9]{1,20}")

# Route name -> (pattern, allowed methods). Patterns are matched with
# fullmatch, so a trailing slash or extra segment is an unknown route.
_ROUTES = {
    "collection": (re.compile(r"/api/questions"), ("GET", "POST")),
    "question": (re.compile(r"/api/questions/(?P<id>[^/]+)"), ("GET", "PUT")),
    "archive": (re.compile(r"/api/questions/(?P<id>[^/]+)/archive"), ("POST",)),
    "unarchive": (re.compile(r"/api/questions/(?P<id>[^/]+)/unarchive"), ("POST",)),
    "grading": (re.compile(r"/api/questions/(?P<id>[^/]+)/grading"), ("GET",)),
}

_CORS_HEADERS = {
    "Access-Control-Allow-Methods": "GET, POST, PUT, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
    "Access-Control-Max-Age": "600",
}


class _HttpError(Exception):
    """An error response decided by the handler (not by a lower layer)."""

    def __init__(self, status: int, message: str, headers: Optional[dict[str, str]] = None):
        super().__init__(message)
        self.status = status
        self.message = message
        self.headers = headers or {}


def _match_route(path: str) -> tuple[Optional[str], Optional[re.Match[str]]]:
    for name, (pattern, _methods) in _ROUTES.items():
        match = pattern.fullmatch(path)
        if match:
            return name, match
    return None, None


def _is_grading_path(path: str) -> bool:
    return _match_route(path)[0] == "grading"


def _parse_question_id(raw: str) -> int:
    if not _ID_PATTERN.fullmatch(raw) or int(raw) > _MAX_ID:
        raise _HttpError(HTTPStatus.BAD_REQUEST, "Invalid question ID")
    return int(raw)


def _query_flag(query: str, name: str) -> bool:
    """True only for exactly one ``name=true``; anything else is False."""
    return parse_qs(query, keep_blank_values=True).get(name) == ["true"]


def _parse_json_object(body: bytes) -> dict[str, Any]:
    try:
        data = json.loads(body.decode("utf-8"))
    except (UnicodeDecodeError, ValueError, RecursionError):
        raise _HttpError(HTTPStatus.BAD_REQUEST, "Request body must be valid JSON")
    if not isinstance(data, dict):
        raise _HttpError(HTTPStatus.BAD_REQUEST, "Request body must be a JSON object")
    return data


class LecturerServer(ThreadingHTTPServer):
    """ThreadingHTTPServer that carries the QuestionStorage used by handlers."""

    daemon_threads = True

    def __init__(self, port: int, storage: QuestionStorage):
        self.storage = storage
        super().__init__((HOST, port), LecturerRequestHandler)


class LecturerRequestHandler(BaseHTTPRequestHandler):
    server: LecturerServer
    server_version = "MPLabLecturer/1.0"
    sys_version = ""
    timeout = 30  # seconds a client may take to send its request

    # -- method entry points --------------------------------------------------
    def do_GET(self) -> None:
        self._handle()

    def do_POST(self) -> None:
        self._handle()

    def do_PUT(self) -> None:
        self._handle()

    def do_DELETE(self) -> None:
        self._handle()

    def do_PATCH(self) -> None:
        self._handle()

    def do_HEAD(self) -> None:
        self._handle()

    def do_OPTIONS(self) -> None:
        self._handle()

    # -- request handling -----------------------------------------------------
    def _handle(self) -> None:
        method = self.command
        split = urlsplit(self.path)
        path = split.path
        try:
            body = self._read_body()
            status, payload, headers = self._route(method, path, split.query, body)
        except _HttpError as exc:
            status, payload, headers = exc.status, {"message": exc.message}, exc.headers
        except ValidationError as exc:
            status = HTTPStatus.BAD_REQUEST
            payload = {"message": "Validation failed", "errors": exc.errors}
            headers = {}
        except (QuestionServiceNotFoundError, NotFoundError) as exc:
            status, payload, headers = HTTPStatus.NOT_FOUND, {"message": str(exc)}, {}
        except Exception:
            # Database errors (QuestionServiceDatabaseError, StorageError) and
            # anything unexpected: log the details, return a generic message.
            self.log_error("Internal error handling %s %s", method, path)
            sys.stderr.write(traceback.format_exc())
            status = HTTPStatus.INTERNAL_SERVER_ERROR
            payload, headers = {"message": INTERNAL_ERROR_MESSAGE}, {}
        self._send(status, payload, headers, path)

    def _read_body(self) -> bytes:
        if self.headers.get("Transfer-Encoding"):
            self.close_connection = True
            raise _HttpError(
                HTTPStatus.BAD_REQUEST, "Request body must be sent with Content-Length"
            )
        raw_length = self.headers.get("Content-Length")
        if raw_length is None:
            return b""
        raw_length = raw_length.strip()
        if not _CONTENT_LENGTH_PATTERN.fullmatch(raw_length):
            self.close_connection = True
            raise _HttpError(HTTPStatus.BAD_REQUEST, "Invalid Content-Length header")
        length = int(raw_length)
        if length > MAX_BODY_BYTES:
            # The body is not read, so the connection cannot be reused.
            self.close_connection = True
            raise _HttpError(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Request body is larger than 1 MB")
        return self.rfile.read(length)

    def _route(
        self, method: str, path: str, query: str, body: bytes
    ) -> tuple[int, Any, dict[str, str]]:
        name, match = _match_route(path)
        if name is None:
            raise _HttpError(HTTPStatus.NOT_FOUND, "Not found")

        allowed = _ROUTES[name][1]
        if method == "OPTIONS":
            headers = {"Allow": ", ".join((*allowed, "OPTIONS"))}
            if name != "grading":
                headers.update(_CORS_HEADERS)
            return HTTPStatus.NO_CONTENT, None, headers
        if method not in allowed:
            message = (
                DELETE_MESSAGE
                if method == "DELETE" and name == "question"
                else f"Method {method} is not allowed"
            )
            raise _HttpError(
                HTTPStatus.METHOD_NOT_ALLOWED,
                message,
                {"Allow": ", ".join((*allowed, "OPTIONS"))},
            )

        storage = self.server.storage

        if name == "collection":
            if method == "GET":
                questions = question_queries.list_questions(
                    include_archived=_query_flag(query, "include_archived"),
                    storage=storage,
                )
                return HTTPStatus.OK, questions, {}
            created = question_service.create_question(
                _parse_json_object(body), storage=storage
            )
            return (
                HTTPStatus.CREATED,
                created,
                {"Location": f"/api/questions/{created['id']}"},
            )

        question_id = _parse_question_id(match["id"])

        if name == "question":
            if method == "GET":
                if _query_flag(query, "include_hidden"):
                    question = question_queries.get_question_for_lecturer(
                        question_id, storage=storage
                    )
                else:
                    question = question_queries.get_question_for_student(
                        question_id, storage=storage
                    )
                return HTTPStatus.OK, question, {}
            updated = question_service.update_question(
                question_id, _parse_json_object(body), storage=storage
            )
            return HTTPStatus.OK, updated, {}

        if name == "archive":
            return HTTPStatus.OK, question_service.archive_question(question_id, storage=storage), {}

        if name == "unarchive":
            return HTTPStatus.OK, question_service.unarchive_question(question_id, storage=storage), {}

        # name == "grading"
        return HTTPStatus.OK, question_queries.get_grading(question_id, storage=storage), {}

    # -- responses ------------------------------------------------------------
    def _send(self, status: int, payload: Any, headers: dict[str, str], path: str) -> None:
        body = b"" if payload is None else json.dumps(payload).encode("utf-8")
        self.send_response(status)
        if not _is_grading_path(path):
            self.send_header("Access-Control-Allow-Origin", "*")
        if payload is not None:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        if status != HTTPStatus.NO_CONTENT:
            self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        for key, value in headers.items():
            self.send_header(key, value)
        self.end_headers()
        if body and self.command != "HEAD":
            self.wfile.write(body)

    def send_error(self, code: int, message: Optional[str] = None, explain: Optional[str] = None) -> None:
        """JSON instead of the default HTML page, for errors raised by the
        base class (malformed request line, unknown method, ...)."""
        self.close_connection = True
        if code == HTTPStatus.NOT_IMPLEMENTED:  # unknown method, e.g. "FOO"
            code = HTTPStatus.METHOD_NOT_ALLOWED
        try:
            phrase = HTTPStatus(code).phrase
        except ValueError:
            phrase = "Error"
        path = urlsplit(getattr(self, "path", "") or "").path
        self._send(code, {"message": phrase}, {}, path)


def make_server(port: int = DEFAULT_PORT, storage: Optional[QuestionStorage] = None) -> LecturerServer:
    """Create (but do not start) the server on 127.0.0.1:``port``.

    ``port=0`` picks a free port (see ``server.server_port``), for tests.
    """
    return LecturerServer(port, storage if storage is not None else QuestionStorage())


def _port_from_env() -> int:
    raw = os.environ.get(PORT_ENV_VAR, "").strip()
    if not raw:
        return DEFAULT_PORT
    try:
        port = int(raw)
    except ValueError:
        port = 0
    if not 1 <= port <= 65535:
        raise SystemExit(f"{PORT_ENV_VAR} must be an integer from 1 to 65535, got {raw!r}")
    return port


def main() -> None:
    port = _port_from_env()
    server = make_server(port)
    print(
        f"Lecturer API listening on http://{HOST}:{server.server_port} "
        f"(database: {server.storage.db_path})",
        file=sys.stderr,
        flush=True,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
