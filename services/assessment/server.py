"""HTTP API for Group 5's automated assessment service (Part C)."""

from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from services.assessment.assessor import (
    AssessmentValidationError,
    sanitize_results_for_student,
)
from services.assessment.execute_client import ControllerBusyError, ExecuteClientError
from services.assessment.grading_client import GradingClientError, GradingNotFoundError
from services.assessment.service import assess_question

DEFAULT_PORT = 8001
MAX_BODY_BYTES = 2 * 1024 * 1024


class AssessmentHandler(BaseHTTPRequestHandler):
    """Accept POST /api/assess and return grading results as JSON."""

    def _send_json(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_request(self) -> dict:
        content_type = self.headers.get("Content-Type", "application/json")
        if content_type.split(";", 1)[0].strip().lower() != "application/json":
            raise ValueError("Content-Type must be application/json")

        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError as exc:
            raise ValueError("Content-Length is required") from exc
        if length < 0 or length > MAX_BODY_BYTES:
            raise ValueError("Invalid request size (maximum 2 MiB)")

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValueError("Request body must be valid JSON") from exc
        if not isinstance(payload, dict):
            raise ValueError("Request body must be a JSON object")
        return payload

    def do_POST(self) -> None:
        url = urlsplit(self.path)
        if url.path != "/api/assess":
            self._send_json(404, {"error": "Endpoint not found"})
            return

        try:
            params = parse_qs(url.query, keep_blank_values=True)
            student_value = params.get("student", ["false"])
            if len(student_value) != 1 or student_value[0].lower() not in ("true", "false"):
                raise ValueError("student must be true or false")
            student_view = student_value[0].lower() == "true"

            request = self._read_request()
            question_id = request.get("question_id")
            source_code = request.get("source_code")
            if type(question_id) is not int or question_id <= 0:
                raise ValueError("question_id must be a positive integer")
            if not isinstance(source_code, str):
                raise ValueError("source_code must be a string")

            result = dict(assess_question(question_id, source_code))
            if student_view:
                result["results"] = sanitize_results_for_student(result["results"])
            if "submission_id" in request:
                result["submission_id"] = request["submission_id"]
            self._send_json(200, result)

        except (ValueError, AssessmentValidationError) as exc:
            self._send_json(400, {"error": str(exc)})
        except GradingNotFoundError:
            self._send_json(404, {"error": "Grading for this question was not found"})
        except ControllerBusyError:
            self._send_json(503, {"error": "Execution controller is busy; try again"})
        except (GradingClientError, ExecuteClientError):
            self._send_json(502, {"error": "An upstream assessment service failed"})
        except Exception as exc:
            self.log_error("Assessment failed: %s", exc)
            self._send_json(500, {"error": "Internal assessment server error"})


def main() -> None:
    port = int(os.environ.get("MPLAB_ASSESSMENT_PORT", str(DEFAULT_PORT)))
    if not (1 <= port <= 65535):
        raise ValueError("MPLAB_ASSESSMENT_PORT must be between 1 and 65535")
    server = ThreadingHTTPServer(("127.0.0.1", port), AssessmentHandler)
    print(f"Assessment API listening at http://127.0.0.1:{port}/api/assess", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
