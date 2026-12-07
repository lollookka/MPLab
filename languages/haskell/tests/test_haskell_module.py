"""Tests for the Haskell execution module. Run with:

    python3 -m unittest discover -s languages/haskell/tests -v
"""

import json
import os
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
HASKELL_DIR = os.path.abspath(os.path.join(HERE, ".."))
REPO_ROOT = os.path.abspath(os.path.join(HASKELL_DIR, "..", ".."))
LAUNCHER = os.path.join(HASKELL_DIR, "execute")
RESPONSE_FIELDS = {"status", "stdout", "stderr", "exit_code", "execution_time_ms"}

sys.path.insert(0, HASKELL_DIR)
import executor  # noqa: E402


def run_module(request, raw=None):
    env = {**os.environ, "MPLAB_HASKELL_SANDBOX": "local"}
    return subprocess.run(
        [LAUNCHER],
        input=raw if raw is not None else json.dumps(request).encode("utf-8"),
        cwd=REPO_ROOT,
        capture_output=True,
        timeout=30,
        env=env,
        check=False,
    )


@unittest.skipUnless(shutil.which("ghc"), "GHC is not available")
class HaskellModuleTests(unittest.TestCase):
    def test_launcher_compiles_and_runs_source(self):
        proc = run_module(
            {
                "language": "haskell",
                "source_code": 'main :: IO ()\nmain = putStrLn "Hello from Haskell!"\n',
                "stdin": "",
            }
        )
        self.assertEqual(proc.returncode, 0)
        response = json.loads(proc.stdout)
        self.assertEqual(set(response), RESPONSE_FIELDS)
        self.assertEqual(response["status"], "success")
        self.assertEqual(response["stdout"], "Hello from Haskell!\n")
        self.assertEqual(response["exit_code"], 0)
        self.assertIsInstance(response["execution_time_ms"], int)

    def test_stdin_is_passed_to_program(self):
        proc = run_module(
            {
                "language": "haskell",
                "source_code": (
                    "main :: IO ()\n"
                    "main = getLine >>= putStrLn . (\"Hello, \" ++)\n"
                ),
                "stdin": "MPLab\n",
            }
        )
        response = json.loads(proc.stdout)
        self.assertEqual(response["status"], "success")
        self.assertEqual(response["stdout"], "Hello, MPLab\n")

    def test_compile_error_has_no_execution_metadata(self):
        proc = run_module(
            {"language": "haskell", "source_code": "main = putStrLn (1 :: Int)\n"}
        )
        response = json.loads(proc.stdout)
        self.assertEqual(response["status"], "compile_error")
        self.assertEqual(response["stdout"], "")
        self.assertTrue(response["stderr"])
        self.assertIsNone(response["exit_code"])
        self.assertIsNone(response["execution_time_ms"])

    def test_runtime_error_returns_program_exit_code(self):
        proc = run_module(
            {
                "language": "haskell",
                "source_code": 'main :: IO ()\nmain = error "runtime failure"\n',
            }
        )
        response = json.loads(proc.stdout)
        self.assertEqual(response["status"], "runtime_error")
        self.assertNotEqual(response["exit_code"], 0)
        self.assertIn("runtime failure", response["stderr"])

    def test_run_timeout_uses_api_response(self):
        with (
            patch.object(executor, "_compile", return_value=(False, 0, b"", b"", 1)),
            patch.object(
                executor,
                "_run_program",
                return_value=(True, None, b"partial output", b"", 1000),
            ),
        ):
            response = executor.execute(
                {
                    "language": "haskell",
                    "source_code": "main :: IO ()\nmain = pure ()\n",
                }
            )
        self.assertEqual(response["status"], "timeout")
        self.assertEqual(response["stdout"], "partial output")
        self.assertIsNone(response["exit_code"])
        self.assertEqual(response["execution_time_ms"], 5000)

    def test_process_timeout_stops_child(self):
        timed_out, code, _, _, _ = executor._run_command(
            [sys.executable, "-c", "import time; time.sleep(2)"],
            REPO_ROOT,
            b"",
            0.1,
        )
        self.assertTrue(timed_out)
        self.assertIsNone(code)

    def test_unsupported_language_and_malformed_request(self):
        unsupported = executor.execute({"language": "java", "source_code": ""})
        self.assertEqual(unsupported, executor._response("unsupported_language"))
        malformed = executor.execute(None)
        self.assertEqual(malformed["status"], "internal_error")
        self.assertEqual(set(malformed), RESPONSE_FIELDS)

    def test_docker_command_enforces_isolation(self):
        command = executor._docker_cmd(
            "mplab-haskell-run-test", "/tmp/work", False, 5, ["./program"]
        )
        for flag in (
            "--network", "none", "--memory=256m", "--memory-swap=256m",
            "--cpus=1", "--pids-limit=64", "--read-only", "--cap-drop=ALL",
            "--security-opt=no-new-privileges", "/tmp/work:/code:ro",
            "haskell:9.6.7-slim-bullseye",
        ):
            self.assertIn(flag, command)
        image_index = command.index("haskell:9.6.7-slim-bullseye")
        self.assertEqual(
            command[image_index + 1:],
            ["timeout", "--kill-after=1", "5", "./program"],
        )

    def test_output_is_capped_even_for_invalid_utf8(self):
        output = executor._clip(b"\xff" * (executor.OUTPUT_LIMIT_BYTES + 1))
        self.assertLessEqual(len(output.encode("utf-8")), executor.OUTPUT_LIMIT_BYTES)


if __name__ == "__main__":
    unittest.main()
