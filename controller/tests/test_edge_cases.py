"""Edge-case tests for the execution controller with the real C++ module (Group 2, Task 7.2).

``api.rs`` tests the controller alone with fake modules, and
``integration_check.py`` runs the normal cases for every language. This file
sends the controller the requests that a broken or hostile client would send,
and checks that it stays usable afterwards.

Starts its own controller (needs cargo, Docker and ``gcc:13``). To use one
that is already running, set MPLAB_URL. Run from the repo root:

    python3 -m unittest discover -s controller/tests -p test_edge_cases.py -v
"""

from concurrent.futures import ThreadPoolExecutor
import http.client
import json
import os
import sys
import time
import unittest
from urllib.parse import urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import integration_check as ic  # noqa: E402

HELLO = '#include <iostream>\nint main(){ std::cout << "ok"; }'
ECHO = "#include <iostream>\nint main(){ int n = 0; std::cin >> n; std::cout << n; }"
LOOP = "int main(){ for(;;){} }"
BODY_LIMIT = 1024 * 1024

BASE = None
_proc = None


def setUpModule():
    global BASE, _proc
    BASE = os.environ.get("MPLAB_URL", "").rstrip("/")
    if not BASE:
        _proc, BASE = ic.start_controller(ic.repo_root())


def tearDownModule():
    if _proc is not None:
        ic.stop_process(_proc)


def post_raw(data):
    """POST exact bytes, so a test can send something that is not valid JSON."""
    conn = http.client.HTTPConnection(urlsplit(BASE).netloc, timeout=65)
    try:
        conn.request("POST", "/api/execute", body=data, headers={"Content-Type": "application/json"})
        resp = conn.getresponse()
        return resp.status, json.loads(resp.read())
    finally:
        conn.close()


def post(**fields):
    return post_raw(json.dumps(fields).encode("utf-8"))


def cpp(source, **extra):
    return post(language="cpp", source_code=source, **extra)


class ControllerCase(unittest.TestCase):
    def assertAnswer(self, result, http_code, status):
        code, body = result
        self.assertIsNone(ic.validate_spec_response(body), body)
        self.assertEqual((code, body["status"]), (http_code, status), body["stderr"][:300])
        return body


class BadRequestTests(ControllerCase):
    """Rejected before any module starts, and still in the five-field format."""

    def test_bodies_that_are_not_a_json_object(self):
        for data in (b"", b"{", b"null", b"[]", b'"cpp"', b"\xff\xfe"):
            with self.subTest(data=data):
                self.assertAnswer(post_raw(data), 400, "internal_error")

    def test_source_code_missing_or_not_text(self):
        for fields in ({}, {"source_code": None}, {"source_code": 5}, {"source_code": ["x"]}):
            with self.subTest(fields=fields):
                self.assertAnswer(post(language="cpp", **fields), 400, "internal_error")

    def test_stdin_that_is_not_text(self):
        for stdin in (5, True, ["1"], {"a": 1}):
            with self.subTest(stdin=stdin):
                self.assertAnswer(cpp(HELLO, stdin=stdin), 400, "internal_error")

    def test_language_names_that_only_look_right(self):
        """Includes a path, which must never reach the file system."""
        for language in ("C++", "CPP", " cpp", "cpp ", "", "../languages/cpp", None, 5):
            with self.subTest(language=language):
                self.assertAnswer(
                    post(language=language, source_code=HELLO), 200, "unsupported_language"
                )

    def test_body_over_1_mb(self):
        self.assertAnswer(cpp("/" * (BODY_LIMIT + 1)), 413, "internal_error")


class MissingInputTests(ControllerCase):
    def test_no_stdin_null_stdin_and_empty_stdin_are_the_same(self):
        for extra in ({}, {"stdin": None}, {"stdin": ""}):
            with self.subTest(extra=extra):
                body = self.assertAnswer(cpp(ECHO, **extra), 200, "success")
                self.assertEqual(body["stdout"], "0")

    def test_empty_source_is_a_compile_error(self):
        self.assertAnswer(cpp(""), 200, "compile_error")

    def test_source_just_under_the_body_limit_runs(self):
        source = HELLO + "\n//" + "x" * (BODY_LIMIT - 1000)
        self.assertEqual(self.assertAnswer(cpp(source), 200, "success")["stdout"], "ok")


class LongRunningTests(ControllerCase):
    def test_infinite_loop(self):
        body = self.assertAnswer(cpp(LOOP), 200, "timeout")
        self.assertEqual((body["exit_code"], body["execution_time_ms"]), (None, 5000))

    def test_huge_output_is_cut_to_64_kb(self):
        body = self.assertAnswer(
            cpp("#include <iostream>\nint main(){ for (int i = 0; i < 2000000; ++i) std::cout << 'a'; }"),
            200,
            "success",
        )
        self.assertEqual(body["stdout"], "a" * ic.OUTPUT_LIMIT_BYTES)

    def test_other_requests_are_answered_during_infinite_loops(self):
        with ThreadPoolExecutor(3) as pool:
            loops = [pool.submit(cpp, LOOP) for _ in range(2)]
            time.sleep(1)
            started = time.monotonic()
            code, _, _ = ic.http_call(f"{BASE}/api/languages", timeout_s=5)
            self.assertEqual(code, 200)
            self.assertLess(time.monotonic() - started, 1)
            self.assertAnswer(cpp(HELLO), 200, "success")
            for loop in loops:
                self.assertAnswer(loop.result(), 200, "timeout")

    def test_parallel_programs_do_not_mix_their_answers(self):
        numbers = list(range(100, 108))
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda n: cpp(ECHO, stdin=str(n)), numbers))
        outputs = [self.assertAnswer(r, 200, "success")["stdout"] for r in results]
        self.assertEqual(outputs, [str(n) for n in numbers])

    def test_client_that_disconnects_does_not_break_the_controller(self):
        conn = http.client.HTTPConnection(urlsplit(BASE).netloc, timeout=5)
        conn.request("POST", "/api/execute", body=json.dumps({"language": "cpp", "source_code": LOOP}))
        time.sleep(0.5)
        conn.close()
        self.assertAnswer(cpp(HELLO), 200, "success")


if __name__ == "__main__":
    unittest.main()
