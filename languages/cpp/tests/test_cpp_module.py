"""Tests for the MPLab C++ execution module (Group 2).

Stdlib unittest only. Contract and mocked Docker unit tests always run;
end-to-end tests skip with a clear reason when Docker or ``gcc:13`` is
unavailable. Run from the repo root:

    python3 -m unittest discover -s languages/cpp/tests -v
"""

import io
import json
import os
import shutil
import subprocess
import sys
import unittest
from unittest.mock import MagicMock, patch

HERE = os.path.dirname(os.path.abspath(__file__))
CPP_DIR = os.path.abspath(os.path.join(HERE, ".."))
REPO_ROOT = os.path.abspath(os.path.join(CPP_DIR, "..", ".."))
EXECUTOR = os.path.join(CPP_DIR, "executor.py")
LAUNCHER = os.path.join(CPP_DIR, "execute")

sys.path.insert(0, CPP_DIR)
import executor  # noqa: E402

HELLO_SOURCE = '#include <iostream>\nint main(){ std::cout << "Hello, MPLab!"; }'
HELLO_OUTPUT = "Hello, MPLab!"

RESPONSE_FIELDS = {
    "status",
    "stdout",
    "stderr",
    "exit_code",
    "execution_time_ms",
}


def _docker_skip_reason():
    if not shutil.which("docker"):
        return "docker CLI not available"
    try:
        info = subprocess.run(["docker", "info"], capture_output=True, timeout=5)
    except Exception as exc:
        return f"docker daemon check failed: {exc}"
    if info.returncode != 0:
        return "docker daemon not reachable"
    try:
        img = subprocess.run(
            ["docker", "image", "inspect", executor.DOCKER_IMAGE],
            capture_output=True,
            timeout=5,
        )
    except Exception as exc:
        return f"docker image inspect failed: {exc}"
    if img.returncode != 0:
        return (
            f"docker image {executor.DOCKER_IMAGE} not found "
            f"(run: docker pull {executor.DOCKER_IMAGE})"
        )
    return None


DOCKER_SKIP = _docker_skip_reason()


def run_module(request, raw=None, launcher=None):
    """Pipe one request to the module; return (exit code, parsed response)."""
    cmd = [launcher] if launcher else ["python3", EXECUTOR]
    proc = subprocess.run(
        cmd,
        input=raw if raw is not None else json.dumps(request).encode("utf-8"),
        cwd=REPO_ROOT,
        capture_output=True,
        timeout=60,
    )
    return proc.returncode, json.loads(proc.stdout.decode("utf-8"))


def _fake_proc(returncode=0, stdout=b"", stderr=b"", timeout_once=False):
    proc = MagicMock()
    proc.returncode = returncode
    proc.stdin = MagicMock()
    proc.stdout = io.BytesIO(stdout)
    proc.stderr = io.BytesIO(stderr)
    if timeout_once:
        proc.wait.side_effect = [subprocess.TimeoutExpired(cmd="docker", timeout=1), None]
    return proc


class ContractTests(unittest.TestCase):
    def test_unsupported_language_exact_shape(self):
        code, r = run_module({"language": "java", "source_code": HELLO_SOURCE})
        self.assertEqual(code, 0)
        self.assertEqual(
            r,
            {
                "status": "unsupported_language",
                "stdout": "",
                "stderr": "",
                "exit_code": None,
                "execution_time_ms": None,
            },
        )

    def test_malformed_envelope(self):
        code, r = run_module(None, raw=b"this is not json")
        self.assertEqual(code, 0)
        self.assertEqual(set(r), RESPONSE_FIELDS)
        self.assertEqual(r["status"], "internal_error")
        self.assertEqual(r["stderr"], "MPLab cpp module: malformed request envelope")
        self.assertEqual(r["stdout"], "")
        self.assertIsNone(r["exit_code"])
        self.assertIsNone(r["execution_time_ms"])


class DockerUnitTests(unittest.TestCase):
    def test_docker_cmd_flags_compile_and_run(self):
        uid_gid = f"{os.getuid()}:{os.getgid()}"
        compile_cmd = executor._docker_cmd(
            "mplab-cpp-compile-123", "/tmp/work", True, 10, ["g++", "main.cpp", "-o", "prog"]
        )
        run_cmd = executor._docker_cmd(
            "mplab-cpp-run-456", "/tmp/work", False, 5, ["./prog"]
        )

        for cmd, mount, limit, inner in [
            (compile_cmd, "/tmp/work:/code", "10", ["g++", "main.cpp", "-o", "prog"]),
            (run_cmd, "/tmp/work:/code:ro", "5", ["./prog"]),
        ]:
            self.assertEqual(cmd[:4], ["docker", "run", "--rm", "-i"])
            for flag in [
                "--network", "none",
                "--memory=256m",
                "--memory-swap=256m",
                "--cpus=1",
                "--pids-limit=64",
                "--read-only",
                "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m",
                "--ulimit", "core=0",
                "--cap-drop=ALL",
                "--security-opt=no-new-privileges",
                "--user", uid_gid,
                "-v", mount,
                "-w", "/code",
                "gcc:13",
            ]:
                self.assertIn(flag, cmd)
            idx = cmd.index("gcc:13")
            self.assertEqual(cmd[idx + 1 :], ["timeout", "--kill-after=1", limit, *inner])

    def test_run_exit_code_mappings(self):
        cases = [
            (0, b"ok", b"", "success", 0, None),
            (124, b"", b"", "runtime_error", 124, None),  # ended at once, so not a timeout
            (137, b"", b"", "runtime_error", 137, "killed by signal SIGKILL"),
            (139, b"", b"", "runtime_error", 139, "killed by signal SIGSEGV"),
            (134, b"", b"terminate called", "runtime_error", 134, "killed by signal SIGABRT"),
            (1, b"", b"bad", "runtime_error", 1, None),
        ]
        for code, out, err, status, exp_code, sig_line in cases:
            with self.subTest(code=code):
                procs = [_fake_proc(0), _fake_proc(code, out, err)]
                with patch("executor.subprocess.Popen", side_effect=procs):
                    r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
                self.assertEqual(r["status"], status)
                self.assertEqual(r["exit_code"], exp_code)
                if sig_line:
                    self.assertIn(sig_line, r["stderr"])
                else:
                    self.assertNotIn("killed by signal", r["stderr"])

    def test_run_limit_needs_both_the_exit_code_and_the_time(self):
        cases = [
            (124, 5200, "timeout"),  # stopped by SIGTERM
            (124, 4900, "runtime_error"),  # the program returned 124 itself
            (137, 6200, "timeout"),  # ignored SIGTERM, stopped by SIGKILL
            (137, 5200, "runtime_error"),  # out of memory
        ]
        for code, elapsed_ms, status in cases:
            with self.subTest(code=code, elapsed_ms=elapsed_ms):
                result = (False, code, b"partial", b"", elapsed_ms)
                with patch("executor._run_container", return_value=result):
                    r = executor._run("/tmp/work", "")
                self.assertEqual(r["status"], status)
                self.assertEqual(r["stdout"], "partial")
                if status == "timeout":
                    self.assertEqual((r["exit_code"], r["execution_time_ms"]), (None, 5000))
                else:
                    self.assertEqual((r["exit_code"], r["execution_time_ms"]), (code, elapsed_ms))

    def test_output_is_cut_between_characters(self):
        limit = executor.OUTPUT_LIMIT_BYTES
        for char in ("a", "\u00e9", "\u20ac", "\U0001f600"):  # 1 to 4 bytes each
            for shift in range(4):
                with self.subTest(char=char, shift=shift):
                    text = executor._clip(b"x" * shift + (char * limit).encode("utf-8"))
                    size = len(text.encode("utf-8"))
                    self.assertLessEqual(size, limit)
                    self.assertGreater(size, limit - 4)
                    self.assertNotIn("\ufffd", text)

    def test_invalid_utf8_stays_in_the_limit(self):
        self.assertEqual(executor._clip(b"ok\xff"), "ok\ufffd")
        text = executor._clip(b"\xff" * executor.OUTPUT_LIMIT_BYTES)
        self.assertLessEqual(len(text.encode("utf-8")), executor.OUTPUT_LIMIT_BYTES)

    def test_host_timeout_kills_run_container(self):
        procs = [_fake_proc(0), _fake_proc(None, b"partial", b"", timeout_once=True)]
        with (
            patch("executor.subprocess.Popen", side_effect=procs),
            patch("executor.subprocess.run") as mock_run,
        ):
            r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(r["status"], "timeout")
        self.assertIsNone(r["exit_code"])
        self.assertEqual(r["execution_time_ms"], 5000)
        kill_args = mock_run.call_args[0][0]
        self.assertEqual(kill_args[:2], ["docker", "kill"])
        self.assertTrue(kill_args[2].startswith("mplab-cpp-run-"))

    def test_host_timeout_kills_compile_container(self):
        procs = [_fake_proc(None, b"", b"", timeout_once=True)]
        with (
            patch("executor.subprocess.Popen", side_effect=procs),
            patch("executor.subprocess.run") as mock_run,
        ):
            r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(r["status"], "compile_error")
        self.assertNotEqual(r["stderr"], "")
        self.assertIsNone(r["exit_code"])
        self.assertIsNone(r["execution_time_ms"])
        kill_args = mock_run.call_args[0][0]
        self.assertEqual(kill_args[:2], ["docker", "kill"])
        self.assertTrue(kill_args[2].startswith("mplab-cpp-compile-"))

    def test_compile_timeout_124_has_non_empty_stderr(self):
        with patch("executor.subprocess.Popen", return_value=_fake_proc(124, b"", b"")):
            r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(r["status"], "compile_error")
        self.assertNotEqual(r["stderr"], "")
        self.assertIsNone(r["exit_code"])
        self.assertIsNone(r["execution_time_ms"])

    def test_docker_errors_return_internal_error(self):
        with patch("executor.subprocess.Popen", side_effect=FileNotFoundError("docker")):
            r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(r["status"], "internal_error")

        with patch(
            "executor.subprocess.Popen",
            return_value=_fake_proc(125, b"", b"docker: Cannot connect to the Docker daemon"),
        ):
            r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(r["status"], "internal_error")

        procs = [
            _fake_proc(0),
            _fake_proc(125, b"", b"docker: Error response from daemon"),
        ]
        with patch("executor.subprocess.Popen", side_effect=procs):
            r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(r["status"], "internal_error")

        with patch(
            "executor.subprocess.Popen",
            return_value=_fake_proc(
                1,
                b"The command 'docker' could not be found in this WSL 2 distro.\n",
                b"",
            ),
        ):
            r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(r["status"], "internal_error")
        self.assertIn("WSL 2", r["stderr"])

        # Student output matching daemon/WSL messages must not spoof internal_error.
        procs = [
            _fake_proc(0),
            _fake_proc(0, b"Cannot connect to the Docker daemon\n", b""),
        ]
        with patch("executor.subprocess.Popen", side_effect=procs):
            r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(r["status"], "success")
        self.assertIn("Cannot connect to the Docker daemon", r["stdout"])

        with patch(
            "executor.subprocess.Popen",
            return_value=_fake_proc(1, b"", b'main.cpp:1: error: "Cannot connect to the Docker daemon"'),
        ):
            r = executor.execute({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(r["status"], "compile_error")


@unittest.skipIf(DOCKER_SKIP, DOCKER_SKIP or "")
class DockerEndToEndTests(unittest.TestCase):
    def test_success_hello_world(self):
        code, r = run_module({"language": "cpp", "source_code": HELLO_SOURCE})
        self.assertEqual(code, 0)
        self.assertEqual(set(r), RESPONSE_FIELDS)
        self.assertEqual(r["status"], "success")
        self.assertEqual(r["stdout"], HELLO_OUTPUT)
        self.assertEqual(r["exit_code"], 0)
        self.assertIsInstance(r["execution_time_ms"], int)
        self.assertGreaterEqual(r["execution_time_ms"], 0)

    def test_stdin_delivered(self):
        r = run_module(
            {
                "language": "cpp",
                "source_code": "#include <iostream>\n#include <string>\n"
                "int main(){ std::string line;\n"
                "while (std::getline(std::cin, line)) std::cout << line << '\\n'; }",
                "stdin": "first line\nsecond line\n",
            }
        )[1]
        self.assertEqual(r["status"], "success")
        self.assertEqual(r["stdout"], "first line\nsecond line\n")

    def test_compile_error(self):
        r = run_module(
            {"language": "cpp", "source_code": "int main(){ int x = 5\n}"}
        )[1]
        self.assertEqual(r["status"], "compile_error")
        self.assertEqual(r["stdout"], "")
        self.assertNotEqual(r["stderr"], "")
        self.assertIsNone(r["exit_code"])
        self.assertIsNone(r["execution_time_ms"])

    def test_runtime_error_uncaught_exception(self):
        r = run_module(
            {
                "language": "cpp",
                "source_code": "#include <stdexcept>\n"
                'int main(){ throw std::runtime_error("boom"); }',
            }
        )[1]
        self.assertEqual(r["status"], "runtime_error")
        self.assertEqual(r["exit_code"], 134)
        self.assertIn("boom", r["stderr"])

    def test_timeout(self):
        r = run_module(
            {
                "language": "cpp",
                "source_code": "int main(){ volatile unsigned long i = 0; for(;;){ ++i; } }",
            }
        )[1]
        self.assertEqual(r["status"], "timeout")
        self.assertIsNone(r["exit_code"])
        self.assertEqual(r["execution_time_ms"], 5000)

    def test_output_cap(self):
        r = run_module(
            {
                "language": "cpp",
                "source_code": "#include <iostream>\n"
                'int main(){ for (int i = 0; i < 20000; ++i) std::cout << "0123456789"; }',
            }
        )[1]
        self.assertEqual(r["status"], "success")
        self.assertLessEqual(len(r["stdout"].encode("utf-8")), 65536)

    def test_launcher_end_to_end(self):
        self.assertTrue(os.access(LAUNCHER, os.X_OK), "execute must be executable")
        code, r = run_module(
            {"language": "cpp", "source_code": HELLO_SOURCE, "stdin": ""},
            launcher=LAUNCHER,
        )
        self.assertEqual(code, 0)
        self.assertEqual(set(r), RESPONSE_FIELDS)
        self.assertEqual(r["status"], "success")
        self.assertEqual(r["stdout"], HELLO_OUTPUT)
        self.assertEqual(r["exit_code"], 0)

    def test_oom_limit(self):
        r = run_module(
            {
                "language": "cpp",
                "source_code": "#include <vector>\n"
                "int main(){\n"
                "  std::vector<char> v(350ULL * 1024 * 1024, 1);\n"
                "  for (size_t i = 0; i < v.size(); i += 4096) v[i] = 2;\n"
                "}",
            }
        )[1]
        self.assertEqual(r["status"], "runtime_error")
        self.assertEqual(r["exit_code"], 137)

    def test_network_blocked(self):
        r = run_module(
            {
                "language": "cpp",
                "source_code": "#include <arpa/inet.h>\n#include <sys/socket.h>\n"
                "int main(){\n"
                "  int s = socket(AF_INET, SOCK_STREAM, 0);\n"
                "  sockaddr_in a{}; a.sin_family = AF_INET; a.sin_port = htons(80);\n"
                '  inet_pton(AF_INET, "1.1.1.1", &a.sin_addr);\n'
                "  return connect(s, (sockaddr*)&a, sizeof(a)) == 0 ? 0 : 1;\n"
                "}",
            }
        )[1]
        self.assertEqual(r["status"], "runtime_error")
        self.assertNotEqual(r["exit_code"], 0)

    def test_readonly_code_dir(self):
        r = run_module(
            {
                "language": "cpp",
                "source_code": "#include <cstdio>\n"
                'int main(){ FILE* f = std::fopen("/code/escape.txt", "w");\n'
                '  if (f) { std::fclose(f); return 1; }\n'
                '  std::puts("readonly"); return 0; }',
            }
        )[1]
        self.assertEqual(r["status"], "success")
        self.assertEqual(r["stdout"].strip(), "readonly")


if __name__ == "__main__":
    unittest.main()
