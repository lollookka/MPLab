"""Unit tests for request parsing and result mapping (no Docker required).

Run from the repository root:

    python3 -m unittest discover -s languages/prolog/tests -v
"""

import json
import os
import sys
import unittest

PROLOG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, PROLOG_DIR)

import mapping  # noqa: E402
from contract import NO_MAIN_EXIT_CODE, NO_MAIN_MARKER, OUTPUT_LIMIT_BYTES, RunResult  # noqa: E402

FIELDS = {"status", "stdout", "stderr", "exit_code", "execution_time_ms"}


# What `timeout --verbose` and Docker really print (checked in the image).
TIMEOUT_TERM = "timeout: sending signal TERM to command \u2018swipl\u2019\n".encode()
TIMEOUT_KILL = "timeout: sending signal KILL to command \u2018swipl\u2019\n".encode()
NO_IMAGE = b"docker: Error response from daemon: No such image: mplab-prolog:10.1.21\n"
NO_COMMAND = (b"docker: Error response from daemon: failed to create task for container: "
              b'exec: "timeout": executable file not found in $PATH\n')
NO_SWIPL = "timeout: failed to run command \u2018swipl\u2019: No such file or directory\n".encode()
SWIPL_DENIED = "timeout: failed to run command \u2018swipl\u2019: Permission denied\n".encode()


def run(code, out=b"", err=b"", ms=200, **extra):
    return mapping.map_result(RunResult(exit_code=code, stdout=out, stderr=err, elapsed_ms=ms, **extra))


class ParseRequestTests(unittest.TestCase):
    def parse(self, obj):
        raw = obj if isinstance(obj, bytes) else json.dumps(obj).encode()
        return mapping.parse_request(raw)

    def test_valid_request(self):
        request, early = self.parse({"language": "prolog", "source_code": "main.", "stdin": "x"})
        self.assertIsNone(early)
        self.assertEqual(request["stdin"], "x")

    def test_stdin_defaults_to_empty(self):
        request, early = self.parse({"language": "prolog", "source_code": "main."})
        self.assertIsNone(early)
        self.assertEqual(request["stdin"], "")

    def test_wrong_language_is_unsupported(self):
        _, early = self.parse({"language": "python", "source_code": "x", "stdin": ""})
        self.assertEqual(early, mapping.response("unsupported_language"))

    def test_language_is_case_sensitive(self):
        _, early = self.parse({"language": "Prolog", "source_code": "x", "stdin": ""})
        self.assertEqual(early["status"], "unsupported_language")

    def test_bad_json_is_internal_error(self):
        _, early = self.parse(b"{not json")
        self.assertEqual(early["status"], "internal_error")
        self.assertIsNone(early["exit_code"])
        self.assertIsNone(early["execution_time_ms"])

    def test_non_object_is_internal_error(self):
        _, early = self.parse([1, 2])
        self.assertEqual(early["status"], "internal_error")

    def test_missing_or_wrong_type_fields(self):
        for body in ({"language": "prolog"}, {"language": "prolog", "source_code": 5},
                     {"language": 1, "source_code": "x"}, {"language": "prolog", "source_code": "x", "stdin": None}):
            with self.subTest(body=body):
                self.assertEqual(self.parse(body)[1]["status"], "internal_error")

    def test_source_over_64kb_is_compile_error(self):
        _, early = self.parse({"language": "prolog", "source_code": "a" * (64 * 1024 + 1), "stdin": ""})
        self.assertEqual(early["status"], "compile_error")

    def test_request_over_1mb_is_internal_error(self):
        _, early = mapping.parse_request(b" " * (1024 * 1024 + 1))
        self.assertEqual(early["status"], "internal_error")


class MapResultTests(unittest.TestCase):
    def check_fields(self, reply):
        self.assertEqual(set(reply), FIELDS)

    def test_exit_0_success(self):
        reply = run(0, b"hi\n", ms=123)
        self.check_fields(reply)
        self.assertEqual(reply, mapping.response("success", "hi\n", "", 0, 123))

    def test_warnings_do_not_break_success(self):
        reply = run(0, b"ok\n", b"Warning: /code/main.pl:1:\nWarning:    Singleton variables: [X]\n")
        self.assertEqual(reply["status"], "success")
        self.assertIn("main.pl:1", reply["stderr"])
        self.assertNotIn("/code/", reply["stderr"])

    def test_load_syntax_error_is_compile_error_whatever_the_exit_code(self):
        err = b"ERROR: [Thread main] /code/main.pl:1:22: Syntax error: Operator expected\n"
        for code in (0, 1, 2):
            with self.subTest(code=code):
                reply = run(code, b"still ran\n", err)
                self.assertEqual(reply["status"], "compile_error")
                self.assertEqual(reply["stdout"], "")
                self.assertIsNone(reply["exit_code"])
                self.assertIsNone(reply["execution_time_ms"])
                self.assertEqual(reply["stderr"], "ERROR: main.pl:1:22: Syntax error: Operator expected\n")

    def test_syntax_error_hides_the_no_main_line(self):
        err = (b"ERROR: [Thread main] /code/main.pl:1:22: Syntax error: Operator expected\n"
               + NO_MAIN_MARKER.encode() + b". Define main/0\n")
        self.assertNotIn(NO_MAIN_MARKER, run(NO_MAIN_EXIT_CODE, err=err)["stderr"])

    def test_syntax_error_from_read_on_stdin_is_runtime_error(self):
        err = b"ERROR: [Thread main] -g main: Stream user_input:0:5 Syntax error: Unexpected end of file\n"
        reply = run(2, err=err)
        self.assertEqual(reply["status"], "runtime_error")
        self.assertEqual(reply["exit_code"], 2)

    def test_no_main_is_compile_error(self):
        reply = run(NO_MAIN_EXIT_CODE, err=NO_MAIN_MARKER.encode() + b". Define main/0\n")
        self.assertEqual(reply["status"], "compile_error")
        self.assertIsNone(reply["exit_code"])

    def test_exit_65_without_marker_is_a_normal_runtime_error(self):
        reply = run(NO_MAIN_EXIT_CODE)
        self.assertEqual(reply["status"], "runtime_error")
        self.assertEqual(reply["exit_code"], 65)

    def test_exit_2_is_runtime_error(self):
        reply = run(2, err=b"ERROR: [Thread main] -g main: Unknown procedure: foo/1\n", ms=250)
        self.assertEqual(reply, mapping.response(
            "runtime_error", "", "ERROR: -g main: Unknown procedure: foo/1\n", 2, 250))

    def test_exit_1_with_no_message_gets_goal_failed_note(self):
        reply = run(1)
        self.assertEqual(reply["status"], "runtime_error")
        self.assertEqual(reply["exit_code"], 1)
        self.assertIn("Goal failed", reply["stderr"])

    def test_exit_1_with_a_message_keeps_it_and_drops_halt_line(self):
        err = (b"ERROR: [Thread main] /code/main.pl:1: Initialization goal raised exception:\n"
               b"Warning: [Thread main] Halting with status 1 due to 1 errors and 0 warnings\n")
        reply = run(1, err=err)
        self.assertEqual(reply["stderr"], "ERROR: main.pl:1: Initialization goal raised exception:\n")

    def test_initialization_goal_failed_is_runtime_error(self):
        reply = run(0, err=b"Warning: [Thread main] /code/main.pl:1: Initialization goal failed\n")
        self.assertEqual(reply["status"], "runtime_error")
        self.assertEqual(reply["exit_code"], 1)

    def test_other_exit_codes_pass_through(self):
        self.assertEqual(run(7)["exit_code"], 7)
        self.assertEqual(run(7)["status"], "runtime_error")

    def test_exit_124_from_timeout_is_timeout(self):
        reply = run(124, b"partial", TIMEOUT_TERM, ms=5100)
        # The timeout line itself is removed from stderr.
        self.assertEqual(reply, mapping.response("timeout", "partial", "", None, 5000))

    def test_exit_137_after_sigterm_was_ignored_is_timeout(self):
        reply = run(137, err=TIMEOUT_TERM + TIMEOUT_KILL, ms=6100)
        self.assertEqual(reply, mapping.response("timeout", "", "", None, 5000))

    def test_halt_124_from_the_program_is_runtime_error(self):
        reply = run(124, b"before\n", ms=210)
        self.assertEqual(reply, mapping.response("runtime_error", "before\n", "", 124, 210))

    def test_halt_124_with_full_stderr_before_the_limit_is_runtime_error(self):
        reply = run(124, err=b"x" * OUTPUT_LIMIT_BYTES, ms=900, stderr_truncated=True)
        self.assertEqual((reply["status"], reply["exit_code"]), ("runtime_error", 124))

    def test_timeout_with_full_stderr_is_still_timeout(self):
        # Endless output to stderr: the timeout line is lost past 64 KB,
        # so the elapsed time decides.
        reply = run(124, err=b"x" * OUTPUT_LIMIT_BYTES, ms=5200, stderr_truncated=True)
        self.assertEqual(reply["status"], "timeout")
        self.assertTrue(reply["stderr"].endswith(mapping.STDERR_CUT_NOTE + "\n"))

    def test_host_backstop_is_timeout(self):
        reply = mapping.map_result(RunResult(exit_code=None, timed_out=True, elapsed_ms=8000))
        self.assertEqual(reply["status"], "timeout")
        self.assertEqual(reply["execution_time_ms"], 5000)

    def test_exit_137_early_is_memory_runtime_error(self):
        reply = run(137, ms=900)
        self.assertEqual(reply["status"], "runtime_error")
        self.assertEqual(reply["exit_code"], 137)
        self.assertIn("256 MB", reply["stderr"])

    def test_exit_137_after_the_limit_is_timeout(self):
        self.assertEqual(run(137, ms=6000)["status"], "timeout")

    def test_docker_failures_are_internal_error(self):
        for code, err in ((125, NO_IMAGE), (127, NO_COMMAND), (127, NO_SWIPL), (126, SWIPL_DENIED)):
            with self.subTest(code=code, err=err):
                reply = run(code, err=err)
                self.assertEqual(reply["status"], "internal_error")
                self.assertIsNone(reply["exit_code"])
        self.assertIn("docker build", run(125, err=NO_IMAGE)["stderr"])

    def test_halt_125_to_127_from_the_program_is_runtime_error(self):
        for code in (125, 126, 127):
            with self.subTest(code=code):
                self.assertEqual(run(code, ms=230), mapping.response("runtime_error", "", "", code, 230))
                # Output from the program means swipl ran, so Docker did not fail.
                reply = run(code, b"ran\n", NO_IMAGE, ms=230)
                self.assertEqual((reply["status"], reply["exit_code"]), ("runtime_error", code))

    def test_infra_error_is_internal_error(self):
        reply = mapping.map_result(RunResult(exit_code=None, infra_error="Docker is not installed"))
        self.assertEqual(reply, mapping.internal_error("Docker is not installed"))

    def test_truncated_output_gets_a_note(self):
        reply = run(0, b"a" * OUTPUT_LIMIT_BYTES, stdout_truncated=True)
        self.assertEqual(len(reply["stdout"]), OUTPUT_LIMIT_BYTES)
        self.assertEqual(reply["stderr"], mapping.STDOUT_CUT_NOTE + "\n")

    def test_truncated_stderr_gets_a_note_that_fits(self):
        reply = run(2, err=b"e" * OUTPUT_LIMIT_BYTES, stderr_truncated=True)
        self.assertTrue(reply["stderr"].endswith("e\n" + mapping.STDERR_CUT_NOTE + "\n"))
        self.assertLessEqual(len(reply["stderr"].encode()), OUTPUT_LIMIT_BYTES)

    def test_both_streams_cut_get_both_notes_in_order(self):
        reply = run(0, b"a" * OUTPUT_LIMIT_BYTES, b"e" * OUTPUT_LIMIT_BYTES,
                    stdout_truncated=True, stderr_truncated=True)
        self.assertTrue(reply["stderr"].endswith(
            mapping.STDOUT_CUT_NOTE + "\n" + mapping.STDERR_CUT_NOTE + "\n"))
        self.assertLessEqual(len(reply["stderr"].encode()), OUTPUT_LIMIT_BYTES)

    def test_cut_stderr_drops_a_half_character(self):
        data = ("世" * 30000).encode()[:OUTPUT_LIMIT_BYTES]  # ends mid-character
        reply = run(0, err=data, stderr_truncated=True)
        self.assertNotIn("\ufffd", reply["stderr"])

    def test_compile_error_with_cut_stderr_gets_the_note(self):
        err = b"ERROR: /code/main.pl:1:3: Syntax error: Operator expected\n" + b"e" * OUTPUT_LIMIT_BYTES
        reply = run(1, err=err[:OUTPUT_LIMIT_BYTES], stderr_truncated=True)
        self.assertEqual(reply["status"], "compile_error")
        self.assertTrue(reply["stderr"].endswith(mapping.STDERR_CUT_NOTE + "\n"))

    def test_memory_note_comes_after_the_cut_note(self):
        reply = run(137, err=b"e" * OUTPUT_LIMIT_BYTES, ms=900, stderr_truncated=True)
        self.assertTrue(reply["stderr"].endswith(
            mapping.STDERR_CUT_NOTE + "\n" + mapping.MEMORY_NOTE + "\n"))


class ClipTests(unittest.TestCase):
    def test_short_text_unchanged(self):
        self.assertEqual(mapping.clip_text("héllo 世界".encode()), "héllo 世界")

    def test_clip_never_splits_a_character(self):
        data = ("世" * 30000).encode()  # 90000 bytes
        text = mapping.clip_text(data)
        self.assertLessEqual(len(text.encode()), OUTPUT_LIMIT_BYTES)
        self.assertEqual(set(text), {"世"})

    def test_half_character_at_the_end_is_dropped(self):
        self.assertEqual(mapping.clip_text("ab世".encode()[:-1]), "ab")


if __name__ == "__main__":
    unittest.main()
