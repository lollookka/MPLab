"""Integration tests for the Prolog execution module through
languages/prolog/execute in Docker. Skipped when Docker or the image is
missing. Run from the repository root:

    docker build -t mplab-prolog:10.1.21 languages/prolog/docker
    python3 -m unittest discover -s languages/prolog/tests -v
"""

import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

PROLOG_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
REPO_ROOT = os.path.abspath(os.path.join(PROLOG_DIR, "..", ".."))
LAUNCHER = os.path.join(PROLOG_DIR, "execute")
EXAMPLES = os.path.join(PROLOG_DIR, "examples")
FIELDS = {"status", "stdout", "stderr", "exit_code", "execution_time_ms"}
sys.path.insert(0, PROLOG_DIR)
from contract import DEFAULT_IMAGE, OUTPUT_LIMIT_BYTES  # noqa: E402
import mapping  # noqa: E402

IMAGE = os.environ.get("MPLAB_PROLOG_IMAGE", DEFAULT_IMAGE)


def docker_ready():
    if not shutil.which("docker"):
        return False
    try:
        return subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True,
                              timeout=20, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def call_raw(raw):
    proc = subprocess.run([LAUNCHER], input=raw, cwd=REPO_ROOT, capture_output=True,
                          timeout=30, check=False)
    return proc


def call(source, stdin="", language="prolog"):
    proc = call_raw(json.dumps({"language": language, "source_code": source, "stdin": stdin}).encode())
    assert proc.returncode == 0, proc
    reply = json.loads(proc.stdout)  # exactly one JSON object on stdout
    assert set(reply) == FIELDS, reply
    return reply


def leftover_containers():
    out = subprocess.run(["docker", "ps", "-a", "--filter", "name=mplab-prolog-", "-q"],
                         capture_output=True, text=True, check=False).stdout
    return out.split()


def leftover_dirs():
    return glob.glob(os.path.join(tempfile.gettempdir(), "mplab-prolog-*"))


class NoDockerNeeded(unittest.TestCase):
    """Requests the module answers before it touches Docker."""

    def test_malformed_json(self):
        proc = call_raw(b"{oops")
        self.assertEqual(proc.returncode, 0)
        reply = json.loads(proc.stdout)
        self.assertEqual(reply["status"], "internal_error")
        self.assertIsNone(reply["exit_code"])

    def test_wrong_language(self):
        reply = call("print(1)", language="python")
        self.assertEqual(reply, {"status": "unsupported_language", "stdout": "", "stderr": "",
                                 "exit_code": None, "execution_time_ms": None})

    def test_launcher_is_executable(self):
        self.assertTrue(os.access(LAUNCHER, os.X_OK))


@unittest.skipUnless(docker_ready(), f"Docker or the {IMAGE} image is not available")
class TaskBCases(unittest.TestCase):
    """The swipl results from the Task B mapping table, end to end."""

    def test_1_success(self):
        reply = call("main :- write('Hello from Prolog!'), nl.")
        self.assertEqual(reply["status"], "success")
        self.assertEqual(reply["stdout"], "Hello from Prolog!\n")
        self.assertEqual(reply["exit_code"], 0)
        self.assertIsInstance(reply["execution_time_ms"], int)

    def test_2_syntax_error_is_compile_error(self):
        reply = call("main :- write(hello) nl.")
        self.assertEqual(reply["status"], "compile_error")
        self.assertIn("Syntax error", reply["stderr"])
        self.assertIsNone(reply["exit_code"])
        self.assertIsNone(reply["execution_time_ms"])

    def test_3_exception_is_runtime_error(self):
        reply = call("main :- X is 1/0, write(X).")
        self.assertEqual((reply["status"], reply["exit_code"]), ("runtime_error", 2))
        self.assertIn("zero_divisor", reply["stderr"])

    def test_4_unknown_procedure_is_runtime_error(self):
        reply = call("main :- foo(1).")
        self.assertEqual((reply["status"], reply["exit_code"]), ("runtime_error", 2))
        self.assertIn("foo/1", reply["stderr"])

    def test_5_goal_failed(self):
        reply = call("main :- 1 =:= 2.")
        self.assertEqual((reply["status"], reply["exit_code"]), ("runtime_error", 1))
        self.assertIn("Goal failed", reply["stderr"])

    def test_6_timeout(self):
        reply = call("main :- loop.\nloop :- loop.")
        self.assertEqual(reply["status"], "timeout")
        self.assertIsNone(reply["exit_code"])
        self.assertEqual(reply["execution_time_ms"], 5000)
        self.assertEqual(leftover_containers(), [])

    def test_7_memory_limit(self):
        reply = call("main :- numlist(1, 50000000, L), length(L, N), write(N), nl.")
        self.assertEqual((reply["status"], reply["exit_code"]), ("runtime_error", 137))

    def test_8_halt_code_passes_through(self):
        reply = call("main :- write(x), nl, halt(7).")
        self.assertEqual((reply["status"], reply["exit_code"], reply["stdout"]), ("runtime_error", 7, "x\n"))


@unittest.skipUnless(docker_ready(), f"Docker or the {IMAGE} image is not available")
class ExtraCases(unittest.TestCase):
    def test_stdin_with_read(self):
        reply = call("main :- read(X), Y is X * 2, write(Y), nl.", stdin="21.\n")
        self.assertEqual((reply["status"], reply["stdout"]), ("success", "42\n"))

    def test_stdin_with_read_string(self):
        reply = call("main :- read_string(user_input, _, S), string_upper(S, U), write(U).", stdin="ping\n")
        self.assertEqual(reply["stdout"], "PING\n")

    def test_bad_input_to_read_is_runtime_error_not_compile_error(self):
        reply = call("main :- read(X), write(X).", stdin="abc")
        self.assertEqual(reply["status"], "runtime_error")

    def test_utf8_output(self):
        reply = call("main :- write('héllo 世界 ✓'), nl.")
        self.assertEqual(reply["stdout"], "héllo 世界 ✓\n")

    def test_output_over_64kb_is_cut(self):
        reply = call("main :- forall(between(1, 80000, _), put_char(a)).")
        self.assertEqual(reply["status"], "success")
        self.assertEqual(len(reply["stdout"].encode()), OUTPUT_LIMIT_BYTES)
        self.assertIn("64 KB", reply["stderr"])

    def test_endless_output_still_times_out(self):
        reply = call("main :- repeat, write(a), fail.")
        self.assertEqual(reply["status"], "timeout")
        self.assertEqual(len(reply["stdout"].encode()), OUTPUT_LIMIT_BYTES)

    def test_singleton_warning_is_not_an_error(self):
        reply = call("p(X) :- true.\nmain :- write(ok), nl.")
        self.assertEqual(reply["status"], "success")
        self.assertIn("Singleton", reply["stderr"])

    def test_syntax_error_with_a_valid_main_is_still_compile_error(self):
        reply = call("bad(X :- .\nmain :- write(ran), nl.")
        self.assertEqual(reply["status"], "compile_error")
        self.assertEqual(reply["stdout"], "")

    def test_no_main_is_compile_error(self):
        reply = call("likes(mary, wine).")
        self.assertEqual(reply["status"], "compile_error")
        self.assertIn("main/0", reply["stderr"])

    def test_no_network(self):
        reply = call("main :- catch((tcp_connect('1.1.1.1':80, S, []), close(S), write(connected)),"
                     " _, write(blocked)), nl.")
        self.assertEqual(reply["stdout"], "blocked\n")

    def test_cannot_write_files(self):
        reply = call("main :- catch((open('/code/x.txt', write, S), close(S), write(wrote)),"
                     " _, write(refused)), nl.")
        self.assertEqual(reply["stdout"], "refused\n")

    def test_parallel_runs_and_cleanup(self):
        before = set(leftover_dirs())
        sources = [f"main :- write({n}), nl." for n in range(6)]
        with ThreadPoolExecutor(max_workers=6) as pool:
            replies = list(pool.map(call, sources))
        self.assertEqual([r["stdout"] for r in replies], [f"{n}\n" for n in range(6)])
        self.assertEqual(leftover_containers(), [])
        self.assertEqual(set(leftover_dirs()) - before, set())


@unittest.skipUnless(docker_ready(), f"Docker or the {IMAGE} image is not available")
class ProgramExitCodesAndCutOutput(unittest.TestCase):
    """A program's own halt(124) to halt(127) and halt(137) must not look
    like a timeout or a Docker failure, and cut stderr must say so."""

    def test_halt_124_to_127_are_runtime_errors_with_that_code(self):
        for code in (124, 125, 126, 127):
            with self.subTest(code=code):
                reply = call(f"main :- write(before), nl, halt({code}).")
                self.assertEqual((reply["status"], reply["exit_code"], reply["stdout"]),
                                 ("runtime_error", code, "before\n"))
                self.assertLess(reply["execution_time_ms"], 5000)

    def test_halt_124_to_127_in_initialization_style(self):
        for code in (124, 125, 126, 127):
            with self.subTest(code=code):
                reply = call(f":- initialization(main).\nmain :- halt({code}).")
                self.assertEqual((reply["status"], reply["exit_code"]), ("runtime_error", code))

    def test_halt_137_is_runtime_error_with_that_code(self):
        reply = call("main :- halt(137).")
        self.assertEqual((reply["status"], reply["exit_code"]), ("runtime_error", 137))

    def test_real_timeout_hides_the_timeout_line(self):
        reply = call("main :- repeat, fail.")
        self.assertEqual(reply["status"], "timeout")
        self.assertNotIn("sending signal", reply["stderr"])

    def test_stderr_over_64kb_is_cut_with_a_note(self):
        reply = call("main :- forall(between(1, 80000, _), put_char(user_error, e)).")
        self.assertEqual(reply["status"], "success")
        self.assertTrue(reply["stderr"].endswith(mapping.STDERR_CUT_NOTE + "\n"))
        self.assertLessEqual(len(reply["stderr"].encode()), OUTPUT_LIMIT_BYTES)

    def test_both_streams_over_64kb_get_both_notes(self):
        reply = call("main :- forall(between(1, 80000, _), (put_char(a), put_char(user_error, e))).")
        self.assertEqual(reply["status"], "success")
        self.assertEqual(len(reply["stdout"].encode()), OUTPUT_LIMIT_BYTES)
        self.assertTrue(reply["stderr"].endswith(
            mapping.STDOUT_CUT_NOTE + "\n" + mapping.STDERR_CUT_NOTE + "\n"))

    def test_endless_stderr_still_times_out(self):
        reply = call("main :- repeat, put_char(user_error, e), fail.")
        self.assertEqual(reply["status"], "timeout")
        self.assertTrue(reply["stderr"].endswith(mapping.STDERR_CUT_NOTE + "\n"))


@unittest.skipUnless(docker_ready(), f"Docker or the {IMAGE} image is not available")
class ControllerAndFrontendStyle(unittest.TestCase):
    """The frontend template and controller/tests/integration_check.py use
    ':- initialization(main).' programs that call halt themselves."""

    INIT = ":- initialization(main).\n"

    def test_frontend_template(self):
        reply = call(self.INIT + "\nmain :-\n    write('Hello from Prolog!'), nl,\n    halt.\n")
        self.assertEqual((reply["status"], reply["stdout"]), ("success", "Hello from Prolog!\n"))

    def test_controller_snippets(self):
        cases = [
            ("main :- write('ok'), halt.", "", "success"),
            ("main :- read_string(user_input, _, S), write(S), halt.", "ping\n", "success"),
            (None, "", "compile_error"),
            ("main :- halt(7).", "", "runtime_error"),
            ("loop :- loop.\nmain :- loop.", "", "timeout"),
            ("main :- forall(between(1, 72000, _), put_char('a')), halt.", "", "success"),
        ]
        for body, stdin, status in cases:
            source = ":- broken((." if body is None else self.INIT + body
            with self.subTest(status=status, source=source):
                self.assertEqual(call(source, stdin)["status"], status)

    def test_initialization_without_halt_runs_main_once(self):
        self.assertEqual(call(self.INIT + "main :- write(once), nl.")["stdout"], "once\n")

    def test_initialization_exception_is_runtime_error(self):
        reply = call(self.INIT + "main :- X is 1/0, write(X).")
        self.assertEqual((reply["status"], reply["exit_code"]), ("runtime_error", 1))

    def test_initialization_failure_is_runtime_error(self):
        self.assertEqual(call(self.INIT + "main :- fail.")["status"], "runtime_error")


@unittest.skipUnless(docker_ready(), f"Docker or the {IMAGE} image is not available")
class Examples(unittest.TestCase):
    def test_every_example_matches_its_expected_output(self):
        for path in sorted(glob.glob(os.path.join(EXAMPLES, "*.pl"))):
            name = os.path.splitext(os.path.basename(path))[0]
            with self.subTest(example=name):
                with open(path, encoding="utf-8") as handle:
                    reply = call(handle.read())
                with open(os.path.join(EXAMPLES, "expected", name + ".txt"), encoding="utf-8") as handle:
                    expected = handle.read()
                self.assertEqual(reply["status"], "success", reply["stderr"])
                self.assertEqual(reply["stdout"], expected)


if __name__ == "__main__":
    unittest.main()
