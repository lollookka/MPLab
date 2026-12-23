"""HTTP handler tests without opening a listening port."""

import io
import json
import unittest
from unittest.mock import Mock, patch

from services.assessment.execute_client import ControllerBusyError, ExecuteClientError
from services.assessment.grading_client import GradingClientError, GradingNotFoundError
from services.assessment.server import AssessmentHandler


class AssessmentServerTests(unittest.TestCase):
    def request(self, payload, path="/api/assess", *, raw=False, headers=None):
        data = payload if raw else json.dumps(payload).encode("utf-8")
        handler = AssessmentHandler.__new__(AssessmentHandler)
        handler.path = path
        handler.headers = headers or {
            "Content-Length": str(len(data)),
            "Content-Type": "application/json",
        }
        handler.rfile = io.BytesIO(data)
        handler.wfile = io.BytesIO()
        handler.send_response = Mock()
        handler.send_header = Mock()
        handler.end_headers = Mock()
        handler.log_error = Mock()
        handler.do_POST()
        status = handler.send_response.call_args.args[0]
        return status, json.loads(handler.wfile.getvalue().decode("utf-8"))

    @patch("services.assessment.server.assess_question")
    def test_success_and_submission_id(self, assess):
        assess.return_value = {
            "question_id": 5, "max_mark": 10, "passed": 1,
            "total": 1, "score": 10, "results": [],
        }
        status, body = self.request({
            "question_id": 5, "source_code": "print(1)", "submission_id": "sub-1"
        })
        self.assertEqual(status, 200)
        self.assertEqual(body["score"], 10)
        self.assertEqual(body["submission_id"], "sub-1")
        assess.assert_called_once_with(5, "print(1)")

    @patch("services.assessment.server.assess_question")
    def test_student_view_hides_failed_hidden_details(self, assess):
        assess.return_value = {
            "question_id": 1, "max_mark": 10, "passed": 0,
            "total": 1, "score": 0,
            "results": [{"test_case_id": 11, "is_hidden": True, "passed": False,
                         "status": "success", "expected_stdout": "SECRET",
                         "actual_stdout": "wrong", "message": "some hint"}],
        }
        status, body = self.request(
            {"question_id": 1, "source_code": ""}, path="/api/assess?student=true"
        )
        self.assertEqual(status, 200)
        result = body["results"][0]
        self.assertNotIn("expected_stdout", result)
        self.assertNotIn("actual_stdout", result)
        self.assertEqual(result["message"], "Hidden test case failed.")

    def test_missing_question_id(self):
        self.assertEqual(self.request({"source_code": "x"})[0], 400)

    def test_boolean_question_id_rejected(self):
        self.assertEqual(self.request({"question_id": True, "source_code": "x"})[0], 400)

    def test_invalid_source(self):
        self.assertEqual(self.request({"question_id": 3, "source_code": 42})[0], 400)

    def test_invalid_json(self):
        self.assertEqual(self.request(b"{broken", raw=True)[0], 400)

    def test_wrong_path(self):
        self.assertEqual(self.request({}, path="/wrong")[0], 404)

    def test_bad_student_flag(self):
        self.assertEqual(self.request({}, path="/api/assess?student=oops")[0], 400)

    @patch("services.assessment.server.assess_question")
    def test_grading_not_found(self, assess):
        assess.side_effect = GradingNotFoundError(7)
        self.assertEqual(self.request({"question_id": 7, "source_code": "x"})[0], 404)

    @patch("services.assessment.server.assess_question")
    def test_grading_client_error(self, assess):
        assess.side_effect = GradingClientError("upstream unavailable")
        self.assertEqual(self.request({"question_id": 7, "source_code": "x"})[0], 502)

    @patch("services.assessment.server.assess_question")
    def test_execute_client_error(self, assess):
        assess.side_effect = ExecuteClientError("upstream unavailable")
        self.assertEqual(self.request({"question_id": 7, "source_code": "x"})[0], 502)

    @patch("services.assessment.server.assess_question")
    def test_controller_busy(self, assess):
        assess.side_effect = ControllerBusyError("busy", status_code=503)
        self.assertEqual(self.request({"question_id": 7, "source_code": "x"})[0], 503)

    @patch("services.assessment.server.assess_question")
    def test_unexpected_error(self, assess):
        assess.side_effect = RuntimeError("unhandled")
        self.assertEqual(self.request({"question_id": 7, "source_code": "x"})[0], 500)


if __name__ == "__main__":
    unittest.main()
