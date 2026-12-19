"""Automated tests for the MPLab Python execution module."""

import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PYTHON_DIR = ROOT / "languages" / "python"
LAUNCHER = PYTHON_DIR / "execute"

sys.path.insert(0, str(PYTHON_DIR))

from executor import run_request
from result_handler import format_result


REQUIRED_FIELDS = {
    "status",
    "stdout",
    "stderr",
    "exit_code",
    "execution_time_ms",
}

VALID_STATUSES = {
    "success",
    "compile_error",
    "runtime_error",
    "timeout",
    "unsupported_language",
    "internal_error",
}


class PythonModuleTests(unittest.TestCase):
    """Tests that execute real Python programs through the launcher."""

    def execute_request(self, request):
        result = subprocess.run(
            [str(LAUNCHER)],
            input=json.dumps(request),
            text=True,
            capture_output=True,
            cwd=ROOT,
            timeout=35,
        )

        self.assertEqual(
            result.returncode,
            0,
            msg=f"Launcher failed: {result.stderr}",
        )

        try:
            response = json.loads(result.stdout)
        except json.JSONDecodeError as error:
            self.fail(f"Module returned invalid JSON: {error}\n{result.stdout}")

        self.assertEqual(set(response.keys()), REQUIRED_FIELDS)
        self.assertIn(response["status"], VALID_STATUSES)
        self.assertIsInstance(response["stdout"], str)
        self.assertIsInstance(response["stderr"], str)

        return response

    def request(self, source_code, stdin=""):
        return {
            "language": "python",
            "source_code": source_code,
            "stdin": stdin,
        }

    def test_01_successful_execution(self):
        response = self.execute_request(
            self.request("print(1 + 2)")
        )

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["stdout"], "3\n")
        self.assertEqual(response["exit_code"], 0)
        self.assertIsInstance(response["execution_time_ms"], (int, float))

    def test_02_syntax_error(self):
        response = self.execute_request(
            self.request("def broken(:")
        )

        self.assertEqual(response["status"], "compile_error")
        self.assertIsNone(response["exit_code"])
        self.assertIsNone(response["execution_time_ms"])
        self.assertNotEqual(response["stderr"], "")

    def test_03_runtime_error(self):
        response = self.execute_request(
            self.request("print(1 / 0)")
        )

        self.assertEqual(response["status"], "runtime_error")
        self.assertNotEqual(response["exit_code"], 0)
        self.assertIsInstance(response["execution_time_ms"], (int, float))
        self.assertNotEqual(response["stderr"], "")

    def test_04_standard_input(self):
        response = self.execute_request(
            self.request(
                "name = input()\nprint('Hello ' + name)",
                "Shaif\n",
            )
        )

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["stdout"], "Hello Shaif\n")

    def test_05_empty_line_input(self):
        response = self.execute_request(
            self.request(
                "value = int(input())\nprint(value)",
                "\n",
            )
        )

        self.assertEqual(response["status"], "runtime_error")
        self.assertIn("ValueError", response["stderr"])

    def test_06_execution_timeout(self):
        response = self.execute_request(
            self.request("while True:\n    pass")
        )

        self.assertEqual(response["status"], "timeout")
        self.assertIsNone(response["exit_code"])
        self.assertEqual(response["execution_time_ms"], 5000)

    def test_07_memory_restriction(self):
        source = (
            "data = bytearray(300 * 1024 * 1024)\n"
            "for i in range(0, len(data), 4096):\n"
            "    data[i] = 1\n"
            "print('Allocation completed')"
        )

        response = self.execute_request(self.request(source))

        self.assertEqual(response["status"], "runtime_error")
        self.assertIsInstance(response["exit_code"], int)

    def test_08_output_restriction(self):
        response = self.execute_request(
            self.request("print('A' * 70000, end='')")
        )

        self.assertEqual(response["status"], "success")

        output_size = len(response["stdout"].encode("utf-8"))

        self.assertEqual(output_size, 64 * 1024)
        self.assertEqual(response["exit_code"], 0)

    def test_09_unsupported_language(self):
        request = {
            "language": "rust",
            "source_code": "print('Hello')",
            "stdin": "",
        }

        response = self.execute_request(request)

        self.assertEqual(response["status"], "unsupported_language")
        self.assertIsNone(response["exit_code"])
        self.assertIsNone(response["execution_time_ms"])

    def test_10_invalid_json_request(self):
        result = subprocess.run(
            [str(LAUNCHER)],
            input="this is not JSON",
            text=True,
            capture_output=True,
            cwd=ROOT,
            timeout=35,
        )

        self.assertEqual(result.returncode, 0)
        response = json.loads(result.stdout)

        self.assertEqual(response["status"], "internal_error")
        self.assertIsNone(response["exit_code"])
        self.assertIsNone(response["execution_time_ms"])


class RequestValidationTests(unittest.TestCase):
    """Tests request validation without starting Docker containers."""

    def test_missing_required_field(self):
        result = run_request({
            "language": "python",
            "source_code": "print(1)",
        })

        self.assertEqual(result.phase, "internal_error")

    def test_invalid_request_type(self):
        result = run_request(None)

        self.assertEqual(result.phase, "internal_error")

    def test_invalid_field_type(self):
        result = run_request({
            "language": "python",
            "source_code": 123,
            "stdin": "",
        })

        self.assertEqual(result.phase, "internal_error")

    def test_unsupported_language_validation(self):
        result = run_request({
            "language": "ruby",
            "source_code": "puts 1",
            "stdin": "",
        })

        self.assertEqual(result.phase, "unsupported_language")

    def test_oversized_source(self):
        result = run_request({
            "language": "python",
            "source_code": "A" * (2 * 1024 * 1024 + 1),
            "stdin": "",
        })

        self.assertEqual(result.phase, "internal_error")


class ResultHandlerTests(unittest.TestCase):
    """Tests the conversion of executor results into API responses."""

    def test_success_response(self):
        response = format_result({
            "phase": "run",
            "stdout": b"Hello",
            "stderr": b"",
            "exit_code": 0,
            "execution_time_ms": 10,
        })

        self.assertEqual(response["status"], "success")
        self.assertEqual(response["stdout"], "Hello")
        self.assertEqual(response["exit_code"], 0)

    def test_compile_error_response(self):
        response = format_result({
            "phase": "compile",
            "stderr": b"SyntaxError",
        })

        self.assertEqual(response["status"], "compile_error")
        self.assertIsNone(response["exit_code"])
        self.assertIsNone(response["execution_time_ms"])

    def test_runtime_error_response(self):
        response = format_result({
            "phase": "run",
            "stderr": b"RuntimeError",
            "exit_code": 1,
            "execution_time_ms": 15,
        })

        self.assertEqual(response["status"], "runtime_error")
        self.assertEqual(response["exit_code"], 1)

    def test_timeout_response(self):
        response = format_result({
            "phase": "run",
            "timed_out": True,
            "stdout": b"",
            "stderr": b"",
        })

        self.assertEqual(response["status"], "timeout")
        self.assertIsNone(response["exit_code"])
        self.assertEqual(response["execution_time_ms"], 5000)

    def test_unsupported_language_response(self):
        response = format_result({
            "phase": "unsupported_language",
            "stderr": b"Unsupported language.",
        })

        self.assertEqual(response["status"], "unsupported_language")
        self.assertIsNone(response["exit_code"])

    def test_internal_error_response(self):
        response = format_result({
            "phase": "internal_error",
            "stderr": b"Sandbox unavailable.",
        })

        self.assertEqual(response["status"], "internal_error")
        self.assertIsNone(response["exit_code"])

    def test_exactly_five_api_fields(self):
        response = format_result({
            "phase": "run",
            "stdout": b"OK",
            "stderr": b"",
            "exit_code": 0,
            "execution_time_ms": 5,
        })

        self.assertEqual(set(response.keys()), REQUIRED_FIELDS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
