"""Edge-case tests for the MPLab C++ execution module (Group 2, Task 7.2).

Covers what ordinary programs do not: programs that never stop, print too
much, get no input, use too much memory, or are too slow to compile. Every
expected value comes from API_SPEC.md sections 3, 4 and 7.

Needs Docker and the ``gcc:13`` image; skips with a reason otherwise. Run from
the repo root:

    python3 -m unittest discover -s languages/cpp/tests -p test_edge_cases.py -v
"""

import glob
import json
import os
import resource
import subprocess
import sys
import tempfile
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_cpp_module import DOCKER_SKIP, EXECUTOR, REPO_ROOT, RESPONSE_FIELDS  # noqa: E402

OUTPUT_LIMIT = 64 * 1024
TOTAL_LIMIT_S = 30  # API_SPEC section 7, rule 5
MODULE_MEMORY_MB = 200  # generous: the module only needs to keep 64 KB of output


def run_cpp(source, stdin=""):
    """Send one program to the module and check the rules every answer must meet."""
    request = {"language": "cpp", "source_code": source, "stdin": stdin}
    started = time.monotonic()
    proc = subprocess.run(
        ["python3", EXECUTOR],
        input=json.dumps(request).encode("utf-8"),
        cwd=REPO_ROOT,
        capture_output=True,
        timeout=60,
    )
    elapsed = time.monotonic() - started
    assert proc.returncode == 0, f"module exited with {proc.returncode}: {proc.stderr[-500:]}"
    response = json.loads(proc.stdout)
    assert set(response) == RESPONSE_FIELDS, f"wrong fields: {sorted(response)}"
    assert elapsed < TOTAL_LIMIT_S, f"module took {elapsed:.1f} s"
    return response


@unittest.skipIf(DOCKER_SKIP, DOCKER_SKIP or "")
class EdgeCase(unittest.TestCase):
    """Shared assertions. Holds no tests itself."""

    def assertSuccess(self, r, stdout=None):
        self.assertEqual((r["status"], r["exit_code"]), ("success", 0), r["stderr"][:300])
        if stdout is not None:
            self.assertEqual(r["stdout"], stdout)

    def assertTimeout(self, r):
        self.assertEqual(
            (r["status"], r["exit_code"], r["execution_time_ms"]), ("timeout", None, 5000)
        )

    def assertRuntimeError(self, r, exit_code):
        self.assertEqual((r["status"], r["exit_code"]), ("runtime_error", exit_code))
        self.assertIsInstance(r["execution_time_ms"], int)

    def assertCompileError(self, r):
        self.assertEqual(
            (r["status"], r["exit_code"], r["execution_time_ms"]), ("compile_error", None, None)
        )
        self.assertNotEqual(r["stderr"], "", "compile_error needs a message in stderr")


class InfiniteLoopTests(EdgeCase):
    def test_sleeping_forever(self):
        """Uses no CPU, so a limit that only counted CPU time would miss it."""
        self.assertTimeout(run_cpp("#include <unistd.h>\nint main(){ for(;;) pause(); }"))

    def test_output_before_the_loop_is_kept(self):
        r = run_cpp(
            "#include <iostream>\n"
            'int main(){ std::cout << "step 1" << std::endl; for(;;){} }'
        )
        self.assertTimeout(r)
        self.assertEqual(r["stdout"], "step 1\n")

    def test_loop_that_ignores_the_stop_signal(self):
        """SIGTERM is ignored, so the sandbox has to use SIGKILL. Still a timeout."""
        r = run_cpp("#include <csignal>\nint main(){ std::signal(SIGTERM, SIG_IGN); for(;;){} }")
        self.assertTimeout(r)

    def test_program_just_under_the_limit_succeeds(self):
        r = run_cpp(
            "#include <unistd.h>\n#include <iostream>\n"
            'int main(){ sleep(3); std::cout << "done"; }'
        )
        self.assertSuccess(r, "done")
        self.assertGreaterEqual(r["execution_time_ms"], 3000)

    def test_exit_code_124_is_not_a_timeout(self):
        """124 is also what the `timeout` command returns. The program chose it here."""
        self.assertRuntimeError(run_cpp("int main(){ return 124; }"), 124)


class HugeOutputTests(EdgeCase):
    def test_exactly_64_kb_is_not_cut(self):
        r = run_cpp(
            "#include <iostream>\n#include <string>\n"
            f"int main(){{ std::cout << std::string({OUTPUT_LIMIT}, 'a'); }}"
        )
        self.assertSuccess(r, "a" * OUTPUT_LIMIT)

    def test_one_byte_over_is_cut_to_64_kb(self):
        r = run_cpp(
            "#include <iostream>\n#include <string>\n"
            f"int main(){{ std::cout << std::string({OUTPUT_LIMIT}, 'a') << 'b'; }}"
        )
        self.assertSuccess(r, "a" * OUTPUT_LIMIT)

    def test_huge_stderr_is_cut_too(self):
        r = run_cpp(
            "#include <iostream>\n#include <string>\n"
            'int main(){ std::cerr << std::string(200000, \'e\'); std::cout << "ok"; }'
        )
        self.assertSuccess(r, "ok")
        self.assertEqual(r["stderr"], "e" * OUTPUT_LIMIT)

    def test_crash_message_still_fits_after_huge_stderr(self):
        r = run_cpp(
            "#include <iostream>\n#include <string>\n#include <cstdlib>\n"
            "int main(){ std::cerr << std::string(200000, 'e'); std::abort(); }"
        )
        self.assertRuntimeError(r, 134)
        self.assertTrue(r["stderr"].endswith("killed by signal SIGABRT"))
        self.assertLessEqual(len(r["stderr"].encode("utf-8")), OUTPUT_LIMIT)

    def test_cut_inside_a_multi_byte_character_stays_in_the_limit(self):
        """A euro sign is 3 bytes and 65536 is not a multiple of 3."""
        r = run_cpp(
            "#include <cstdio>\n"
            'int main(){ for (int i = 0; i < 30000; ++i) std::fputs("\\xE2\\x82\\xAC", stdout); }'
        )
        self.assertSuccess(r)
        self.assertLessEqual(len(r["stdout"].encode("utf-8")), OUTPUT_LIMIT)

    def test_printing_forever_does_not_fill_the_servers_memory(self):
        """The module must drop extra output, not store it all until the time limit."""
        r = run_cpp(
            "#include <unistd.h>\n#include <cstring>\n"
            "static char b[65536];\n"
            "int main(){ std::memset(b, 'x', sizeof b); for(;;) (void)!write(1, b, sizeof b); }"
        )
        self.assertTimeout(r)
        self.assertEqual(r["stdout"], "x" * OUTPUT_LIMIT)
        # Largest child process so far, in MB (Linux reports KB).
        peak_mb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss // 1024
        self.assertLess(peak_mb, MODULE_MEMORY_MB, f"module used {peak_mb} MB")


class InputTests(EdgeCase):
    def test_missing_input_ends_instead_of_waiting(self):
        r = run_cpp(
            "#include <iostream>\n"
            'int main(){ int n; if (std::cin >> n) std::cout << n; else std::cout << "no input"; }'
        )
        self.assertSuccess(r, "no input")

    def test_fewer_values_than_the_program_reads(self):
        r = run_cpp(
            "#include <iostream>\n"
            'int main(){ int a = 0, b = 0; std::cin >> a >> b; std::cout << a << "," << b; }',
            stdin="7\n",
        )
        self.assertSuccess(r, "7,0")

    def test_text_where_a_number_is_expected(self):
        r = run_cpp(
            "#include <iostream>\n"
            'int main(){ int n; std::cout << (std::cin >> n ? "number" : "not a number"); }',
            stdin="abc\n",
        )
        self.assertSuccess(r, "not a number")

    def test_large_input_arrives_whole(self):
        r = run_cpp(
            "#include <iostream>\n#include <iterator>\n#include <string>\n"
            "int main(){ std::string s((std::istreambuf_iterator<char>(std::cin)), {});"
            " std::cout << s.size(); }",
            stdin="x" * 900_000,
        )
        self.assertSuccess(r, "900000")

    def test_large_input_the_program_never_reads(self):
        r = run_cpp('#include <iostream>\nint main(){ std::cout << "ok"; }', stdin="x" * 900_000)
        self.assertSuccess(r, "ok")

    def test_unicode_input_and_output(self):
        text = "Selamat pagi 你好 €"
        r = run_cpp(
            "#include <iostream>\n#include <string>\n"
            "int main(){ std::string s; std::getline(std::cin, s); std::cout << s; }",
            stdin=text + "\n",
        )
        self.assertSuccess(r, text)


class CrashTests(EdgeCase):
    def test_non_zero_exit_code_is_reported(self):
        self.assertRuntimeError(run_cpp("int main(){ return 42; }"), 42)

    def test_endless_recursion(self):
        r = run_cpp(
            "int f(volatile int n){ volatile char pad[4096]; pad[0] = n; return f(n + 1) + pad[0]; }\n"
            "int main(){ return f(0); }"
        )
        self.assertRuntimeError(r, 139)

    def test_integer_divide_by_zero(self):
        self.assertRuntimeError(run_cpp("int main(){ volatile int a = 10, z = 0; return a / z; }"), 136)

    def test_memory_limit_reached_gradually(self):
        r = run_cpp(
            "#include <cstdlib>\n#include <cstring>\n"
            "int main(){ for(;;){ void* p = std::malloc(1 << 20); if (!p) return 1; std::memset(p, 1, 1 << 20); } }"
        )
        self.assertRuntimeError(r, 137)

    def test_fork_bomb_is_contained(self):
        r = run_cpp("#include <unistd.h>\nint main(){ for(;;) fork(); }")
        self.assertTimeout(r)


class CompileTests(EdgeCase):
    def test_empty_source(self):
        self.assertCompileError(run_cpp(""))

    def test_program_too_slow_to_compile(self):
        """The file includes itself twice, so the work doubles at every level."""
        self.assertCompileError(run_cpp("#include __FILE__\n#include __FILE__\nint main(){}"))

    def test_huge_compiler_error_is_cut(self):
        lines = "\n".join(f"int v{i} = undeclared_name_{i};" for i in range(3000))
        r = run_cpp(lines + "\nint main(){}")
        self.assertCompileError(r)
        self.assertLessEqual(len(r["stderr"].encode("utf-8")), OUTPUT_LIMIT)


@unittest.skipIf(DOCKER_SKIP, DOCKER_SKIP or "")
class CleanupTests(unittest.TestCase):
    def test_nothing_is_left_behind_after_a_timeout(self):
        """API_SPEC section 7, rule 6. Looks only for things that this test added."""

        def leftovers():
            names = subprocess.run(
                ["docker", "ps", "-a", "--filter", "name=^mplab-cpp-", "--format", "{{.Names}}"],
                capture_output=True, text=True, check=True, timeout=20,
            ).stdout.split()
            return set(names) | set(glob.glob(os.path.join(tempfile.gettempdir(), "mplab-cpp-*")))

        before = leftovers()
        self.assertEqual(run_cpp("int main(){ for(;;){} }")["status"], "timeout")
        self.assertEqual(leftovers() - before, set())


if __name__ == "__main__":
    unittest.main()
