"""Task E unit tests for languages/haskell/executor.py (Group 9, Member 4).

These tests isolate the executor's own logic from GHC and Docker with mocks,
so they run on any machine with Python 3:

    python3 -m unittest languages/haskell/tests/test_unit_executor.py -v

Each test's first docstring line starts with its test-case ID (U01, U02, ...),
which the report's test tables refer to.
"""

import io
import json
import os
import signal
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from haskell_test_support import RESPONSE_FIELDS, executor, spec_violation  # noqa: E402

OK_COMPILE = (False, 0, b"", b"", 300)
HELLO = {"language": "haskell", "source_code": 'main = putStrLn "hi"\n', "stdin": ""}


def run_with(compile_result=OK_COMPILE, run_result=None, request=None, mode="docker"):
    """Call executor.execute with the GHC and program stages replaced."""
    with patch.dict(os.environ, {"MPLAB_HASKELL_SANDBOX": mode}), \
            patch.object(executor, "_compile", return_value=compile_result) as comp, \
            patch.object(executor, "_run_program", return_value=run_result) as run:
        response = executor.execute(request or HELLO)
    return response, comp, run


class RequestValidationTests(unittest.TestCase):
    def assertSpec(self, response):
        self.assertIsNone(spec_violation(response), response)

    def test_u01_wrong_language_is_unsupported(self):
        """U01 a language other than 'haskell' returns unsupported_language without compiling"""
        with patch.object(executor, "_compile") as comp:
            response = executor.execute({"language": "Haskell", "source_code": "", "stdin": ""})
        self.assertEqual(response["status"], "unsupported_language")
        comp.assert_not_called()
        self.assertSpec(response)

    def test_u02_malformed_requests_are_internal_errors(self):
        """U02 non-object or wrongly typed requests return internal_error"""
        for bad in (
            None, [], "text",
            {"source_code": "main = pure ()"},
            {"language": "haskell"},
            {"language": "haskell", "source_code": 42},
            {"language": "haskell", "source_code": "x", "stdin": None},
        ):
            with self.subTest(request=bad):
                response = executor.execute(bad)
                self.assertEqual(response["status"], "internal_error")
                self.assertSpec(response)

    def test_u03_missing_stdin_defaults_to_empty(self):
        """U03 a request without stdin is accepted and the program gets empty input"""
        request = {"language": "haskell", "source_code": "main = pure ()"}
        response, _, run = run_with(run_result=(False, 0, b"", b"", 5), request=request)
        self.assertEqual(response["status"], "success")
        self.assertEqual(run.call_args.args[2], b"")

    def test_u04_source_over_64kb_is_compile_error(self):
        """U04 source_code over 64 KB is rejected as compile_error before GHC runs"""
        request = {"language": "haskell", "source_code": "-" * (64 * 1024 + 1), "stdin": ""}
        with patch.object(executor, "_compile") as comp:
            response = executor.execute(request)
        self.assertEqual(response["status"], "compile_error")
        self.assertIn("64 KB", response["stderr"])
        comp.assert_not_called()
        self.assertSpec(response)

    def test_u05_stdin_over_64kb_is_rejected(self):
        """U05 stdin over 64 KB returns internal_error and never runs"""
        request = {"language": "haskell", "source_code": "main = pure ()", "stdin": "x" * (64 * 1024 + 1)}
        with patch.object(executor, "_compile") as comp:
            response = executor.execute(request)
        self.assertEqual(response["status"], "internal_error")
        comp.assert_not_called()

    def test_u06_unknown_sandbox_mode_is_internal_error(self):
        """U06 an unknown MPLAB_HASKELL_SANDBOX value is refused"""
        with patch.dict(os.environ, {"MPLAB_HASKELL_SANDBOX": "none"}):
            response = executor.execute(HELLO)
        self.assertEqual(response["status"], "internal_error")
        self.assertIn("MPLAB_HASKELL_SANDBOX", response["stderr"])

    def test_u07_lone_surrogate_is_internal_error(self):
        """U07 source that cannot be encoded as UTF-8 returns internal_error"""
        request = {"language": "haskell", "source_code": "main = putStrLn \"\ud800\"", "stdin": ""}
        response = executor.execute(request)
        self.assertEqual(response["status"], "internal_error")


class ClassificationTests(unittest.TestCase):
    def assertSpec(self, response):
        self.assertIsNone(spec_violation(response), response)

    def test_u08_success(self):
        """U08 exit code 0 maps to success with stdout and run time"""
        response, _, _ = run_with(run_result=(False, 0, b"hi\n", b"", 42))
        self.assertEqual(response, {
            "status": "success", "stdout": "hi\n", "stderr": "",
            "exit_code": 0, "execution_time_ms": 42,
        })

    def test_u09_ghc_failure_is_compile_error(self):
        """U09 a GHC failure maps to compile_error with diagnostics and null metadata"""
        diag = b"Main.hs:1:8: error: parse error\n"
        response, _, run = run_with(compile_result=(False, 1, b"", diag, 100))
        self.assertEqual(response["status"], "compile_error")
        self.assertIn("parse error", response["stderr"])
        self.assertEqual(response["stdout"], "")
        run.assert_not_called()
        self.assertSpec(response)

    def test_u10_compile_time_limit_is_compile_error(self):
        """U10 GHC exceeding 10 s (host timeout or timeout(1) code 124) is compile_error"""
        for result in ((True, None, b"", b"", 10000), (False, 124, b"", b"", 10000)):
            with self.subTest(result=result[:2]):
                response, _, run = run_with(compile_result=result)
                self.assertEqual(response["status"], "compile_error")
                self.assertIn("10 second", response["stderr"])
                run.assert_not_called()
                self.assertSpec(response)

    def test_u11_nonzero_exit_is_runtime_error(self):
        """U11 a non-zero exit keeps the real exit code, partial stdout and stderr"""
        response, _, _ = run_with(run_result=(False, 3, b"before\n", b"program: boom\n", 77))
        self.assertEqual(response["status"], "runtime_error")
        self.assertEqual(response["exit_code"], 3)
        self.assertEqual(response["stdout"], "before\n")
        self.assertIn("boom", response["stderr"])
        self.assertSpec(response)

    def test_u12_memory_kill_137_is_runtime_error(self):
        """U12 exit 137 (killed by the 256 MB memory limit) is runtime_error"""
        response, _, _ = run_with(run_result=(False, 137, b"", b"", 900))
        self.assertEqual(response["status"], "runtime_error")
        self.assertEqual(response["exit_code"], 137)
        self.assertSpec(response)

    def test_u13_signal_is_reported_as_128_plus_n(self):
        """U13 a program killed by a signal (local mode) reports 128+n and the signal name"""
        response, _, _ = run_with(run_result=(False, -signal.SIGSEGV, b"", b"", 10), mode="local")
        self.assertEqual(response["status"], "runtime_error")
        self.assertEqual(response["exit_code"], 128 + signal.SIGSEGV)
        self.assertIn("SIGSEGV", response["stderr"])
        self.assertSpec(response)

    def test_u14_run_time_limit_is_timeout(self):
        """U14 a run over 5 s is timeout with exit_code null and execution_time_ms 5000"""
        for result in ((True, None, b"part", b"", 8000), (False, 124, b"part", b"", 5001)):
            with self.subTest(result=result[:2]):
                response, _, _ = run_with(run_result=result)
                self.assertEqual(response["status"], "timeout")
                self.assertIsNone(response["exit_code"])
                self.assertEqual(response["execution_time_ms"], 5000)
                self.assertEqual(response["stdout"], "part")
                self.assertSpec(response)

    def test_u15_docker_start_failure_is_internal_error(self):
        """U15 Docker exit codes 125-127 are platform faults, so internal_error"""
        for code in (125, 126, 127):
            with self.subTest(stage="compile", code=code):
                response, _, _ = run_with(compile_result=(False, code, b"", b"docker: error", 5))
                self.assertEqual(response["status"], "internal_error")
                self.assertSpec(response)
            with self.subTest(stage="run", code=code):
                response, _, _ = run_with(run_result=(False, code, b"", b"docker: error", 5))
                self.assertEqual(response["status"], "internal_error")
                self.assertSpec(response)

    def test_u16_missing_toolchain_is_internal_error(self):
        """U16 a missing docker/ghc binary returns internal_error naming the tool"""
        for mode, name in (("docker", "Docker"), ("local", "GHC")):
            with self.subTest(mode=mode), \
                    patch.dict(os.environ, {"MPLAB_HASKELL_SANDBOX": mode}), \
                    patch.object(executor.subprocess, "Popen", side_effect=FileNotFoundError(mode)):
                response = executor.execute(HELLO)
            self.assertEqual(response["status"], "internal_error")
            self.assertIn(name, response["stderr"])

    def test_u17_output_is_capped_at_64kb(self):
        """U17 stdout and stderr are each cut to at most 64 KB, on a UTF-8 boundary"""
        big = ("λ" * 40000).encode("utf-8")  # 80000 bytes, 2 bytes per char
        response, _, _ = run_with(run_result=(False, 0, big, big, 10))
        for field in ("stdout", "stderr"):
            encoded = response[field].encode("utf-8")
            self.assertLessEqual(len(encoded), 64 * 1024)
            self.assertNotIn("\ufffd", response[field])


class ResourceAndContractTests(unittest.TestCase):
    def test_u18_work_directory_is_removed(self):
        """U18 the per-request temp directory is deleted after success and after errors"""
        made = []
        real_mkdtemp = tempfile.mkdtemp

        def spy(*args, **kwargs):
            path = real_mkdtemp(*args, **kwargs)
            made.append(path)
            return path

        with patch.object(executor.tempfile, "mkdtemp", side_effect=spy):
            run_with(run_result=(False, 0, b"", b"", 1))
            run_with(compile_result=(False, 1, b"", b"err", 1))
            with patch.dict(os.environ, {"MPLAB_HASKELL_SANDBOX": "docker"}), \
                    patch.object(executor, "_compile", side_effect=OSError("disk")):
                self.assertEqual(executor.execute(HELLO)["status"], "internal_error")
        self.assertEqual(len(made), 3)
        for path in made:
            self.assertFalse(os.path.exists(path), path)
            self.assertTrue(os.path.basename(path).startswith("mplab-haskell-"))

    def test_u19_container_names_are_unique_and_prefixed(self):
        """U19 Docker container names start with mplab- and never repeat"""
        names = set()
        for _ in range(50):
            _, name = executor._tool_command("docker", "run-x", "/tmp/w", False, 5, "./program", [])
            self.assertTrue(name.startswith("mplab-haskell-"))
            names.add(name)
        self.assertEqual(len(names), 50)

    def test_u20_compile_and_run_use_spec_limits(self):
        """U20 GHC runs with the 10 s limit and the program with the 5 s limit, read-only"""
        with patch.object(executor, "_run_stage", return_value=OK_COMPILE) as stage:
            with tempfile.TemporaryDirectory() as work:
                executor._compile("docker", work)
                executor._run_program("docker", work, b"in")
        compile_call, run_call = stage.call_args_list
        self.assertEqual(compile_call.args[4], 10)
        self.assertTrue(compile_call.args[7])   # source dir writable for GHC
        self.assertEqual(run_call.args[4], 5)
        self.assertFalse(run_call.args[7])      # program sees a read-only dir
        self.assertEqual(run_call.args[3], b"in")

    def test_u21_docker_sandbox_flags(self):
        """U21 the sandbox has no network, 256 MB memory, 1 CPU, 64 pids, no caps, service user"""
        # The container runs as the controller's own UID/GID. DEPLOYMENT.md runs the
        # controller as the unprivileged 'mplab' user, simulated here as 1001.
        with patch.object(executor.os, "getuid", return_value=1001), \
                patch.object(executor.os, "getgid", return_value=1001):
            command = executor._docker_cmd("mplab-haskell-t", "/tmp/w", False, 5, ["./program"])
        joined = " ".join(command)
        for flag in ("--network none", "--memory=256m", "--memory-swap=256m", "--cpus=1",
                     "--pids-limit=64", "--read-only", "--cap-drop=ALL",
                     "--security-opt=no-new-privileges", "/tmp/w:/code:ro", "--rm"):
            self.assertIn(flag, joined)
        self.assertEqual(command[command.index("--user") + 1], "1001:1001")

    def test_u22_main_prints_exactly_one_json_object(self):
        """U22 main() prints one JSON line in the 5-field format for good and bad input"""
        for raw in (b"not json", b"\xff\xfe", b"{}", json.dumps(HELLO).encode()):
            with self.subTest(raw=raw[:20]):
                stdin = io.TextIOWrapper(io.BytesIO(raw))
                out = io.StringIO()
                with patch.object(sys, "stdin", stdin), patch.object(sys, "stdout", out), \
                        patch.object(executor, "_compile", return_value=OK_COMPILE), \
                        patch.object(executor, "_run_program", return_value=(False, 0, b"hi\n", b"", 3)):
                    executor.main()
                lines = out.getvalue().splitlines()
                self.assertEqual(len(lines), 1)
                body = json.loads(lines[0])
                self.assertEqual(set(body), RESPONSE_FIELDS)
                self.assertIsNone(spec_violation(body), body)

    def test_u23_request_over_1mb_is_rejected(self):
        """U23 a request body over 1 MB is treated as malformed"""
        raw = json.dumps({**HELLO, "stdin": "x" * (1024 * 1024)}).encode()
        out = io.StringIO()
        with patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(raw))), \
                patch.object(sys, "stdout", out):
            executor.main()
        self.assertEqual(json.loads(out.getvalue())["status"], "internal_error")

    def test_u24_process_timeout_kills_process_group(self):
        """U24 _run_command kills the whole process group when the limit passes"""
        timed_out, code, _, _, elapsed = executor._run_command(
            ["sh", "-c", "sleep 5 & sleep 5; wait"], tempfile.gettempdir(), b"", 0.3,
        )
        self.assertTrue(timed_out)
        self.assertIsNone(code)
        self.assertLess(elapsed, 2000)


if __name__ == "__main__":
    unittest.main()
