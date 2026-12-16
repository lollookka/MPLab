"""Task E module integration tests (Group 9, Member 4).

These run real Haskell programs through ``languages/haskell/execute`` exactly
as the controller does: one JSON request on stdin, one JSON response on stdout,
working directory = repository root. They need the Docker sandbox image or a
local GHC (see haskell_test_support.py).

    python3 -m unittest languages/haskell/tests/test_integration_module.py -v

Test-case IDs: M01-M09 successful execution, M10-M16 invalid code,
M17-M23 runtime errors, M24-M30 limits, sandbox and module contract.
"""

import json
import os
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from haskell_test_support import (  # noqa: E402
    SANDBOX, SKIP_REASON, haskell_request, leftover_containers, run_launcher, spec_violation,
)


@unittest.skipUnless(SANDBOX, SKIP_REASON)
class ModuleTestCase(unittest.TestCase):
    def run_haskell(self, source, stdin=""):
        proc = run_launcher(haskell_request(source, stdin))
        self.assertEqual(proc.returncode, 0, f"module exited {proc.returncode}: {proc.stderr!r}")
        lines = proc.stdout.decode("utf-8").splitlines()
        self.assertEqual(len(lines), 1, "module must print exactly one JSON object")
        response = json.loads(lines[0])
        self.assertIsNone(spec_violation(response), response)
        return response

    def assertStatus(self, response, status):
        self.assertEqual(response["status"], status, json.dumps(response, ensure_ascii=False)[:600])


class SuccessfulExecutionTests(ModuleTestCase):
    def test_m01_hello_world(self):
        """M01 hello world compiles and runs: success, exit 0, exact stdout"""
        r = self.run_haskell('main :: IO ()\nmain = putStrLn "Hello, MPLab!"\n')
        self.assertStatus(r, "success")
        self.assertEqual(r["stdout"], "Hello, MPLab!\n")
        self.assertEqual(r["stderr"], "")
        self.assertEqual(r["exit_code"], 0)
        self.assertGreaterEqual(r["execution_time_ms"], 0)

    def test_m02_single_line_stdin(self):
        """M02 getLine reads the request's stdin"""
        r = self.run_haskell('main = getLine >>= \\n -> putStrLn ("Hi " ++ n)', "Yuzhe\n")
        self.assertStatus(r, "success")
        self.assertEqual(r["stdout"], "Hi Yuzhe\n")

    def test_m03_multi_line_stdin_with_interact(self):
        """M03 interact/lazy input: sums numbers on several stdin lines"""
        r = self.run_haskell("main = interact $ \\s -> show (sum (map read (lines s) :: [Int])) ++ \"\\n\"",
                             "10\n20\n12\n")
        self.assertStatus(r, "success")
        self.assertEqual(r["stdout"], "42\n")

    def test_m04_unicode_output(self):
        """M04 UTF-8 source and output survive the round trip"""
        r = self.run_haskell('main = putStrLn "你好, λ-calculus ✓"')
        self.assertStatus(r, "success")
        self.assertEqual(r["stdout"], "你好, λ-calculus ✓\n")

    def test_m05_explicit_module_header_and_imports(self):
        """M05 'module Main where' with base and containers imports"""
        src = ("module Main where\n"
               "import qualified Data.Map as M\n"
               "import Data.List (sortBy)\n"
               "import Data.Ord (comparing)\n"
               "main :: IO ()\n"
               "main = do\n"
               "  let m = M.fromListWith (+) [(w, 1 :: Int) | w <- words \"a b a c b a\"]\n"
               "  mapM_ print (sortBy (comparing snd) (M.toList m))\n")
        r = self.run_haskell(src)
        self.assertStatus(r, "success")
        self.assertEqual(r["stdout"], '("c",1)\n("b",2)\n("a",3)\n')

    def test_m06_language_pragma(self):
        """M06 a LANGUAGE pragma (LambdaCase) is honoured"""
        src = ("{-# LANGUAGE LambdaCase #-}\n"
               "main = mapM_ (putStrLn . \\case { 0 -> \"zero\"; _ -> \"other\" }) [0, 1 :: Int]\n")
        r = self.run_haskell(src)
        self.assertStatus(r, "success")
        self.assertEqual(r["stdout"], "zero\nother\n")

    def test_m07_laziness_infinite_list(self):
        """M07 lazy evaluation: take from an infinite list terminates"""
        r = self.run_haskell("main = print (take 5 (filter even [1..]))")
        self.assertStatus(r, "success")
        self.assertEqual(r["stdout"], "[2,4,6,8,10]\n")

    def test_m08_crlf_line_endings(self):
        """M08 source pasted with Windows CRLF line endings still compiles"""
        r = self.run_haskell('main :: IO ()\r\nmain = putStrLn "crlf ok"\r\n')
        self.assertStatus(r, "success")
        self.assertEqual(r["stdout"], "crlf ok\n")

    def test_m09_warnings_do_not_fail_compilation(self):
        """M09 an unused import (warning only) is not a compile error"""
        r = self.run_haskell("import Data.Char\nmain = print (1 + 1)")
        self.assertStatus(r, "success")
        self.assertEqual(r["stdout"], "2\n")


class InvalidCodeTests(ModuleTestCase):
    def assertCompileError(self, source, *needles):
        r = self.run_haskell(source)
        self.assertStatus(r, "compile_error")
        self.assertEqual(r["stdout"], "")
        for needle in needles:
            self.assertIn(needle, r["stderr"])
        return r

    def test_m10_syntax_error(self):
        """M10 syntax error: parse error with line:column location"""
        self.assertCompileError("main = (", "parse error", "Main.hs:1:")

    def test_m11_type_error(self):
        """M11 static type error is caught before the program runs"""
        self.assertCompileError('main = putStrLn (1 :: Int)', "Couldn't match")

    def test_m12_variable_not_in_scope(self):
        """M12 unbound identifier (scope error)"""
        self.assertCompileError("main = print undefinedName", "not in scope")

    def test_m13_missing_main(self):
        """M13 program without main"""
        self.assertCompileError("double x = x * 2", "main")

    def test_m14_wrong_module_name(self):
        """M14 a module not named Main produces no executable: compile_error, not a crash"""
        self.assertCompileError('module Foo where\nmain = putStrLn "x"', "Main")

    def test_m15_empty_source(self):
        """M15 empty source_code"""
        self.assertCompileError("", "main")

    def test_m16_unknown_import(self):
        """M16 import of a package that is not installed"""
        self.assertCompileError("import Data.Text.NotAModule\nmain = pure ()", "Could not find module")


class RuntimeErrorTests(ModuleTestCase):
    def assertRuntimeError(self, source, exit_code=None, needle=None, stdin=""):
        r = self.run_haskell(source, stdin)
        self.assertStatus(r, "runtime_error")
        if exit_code is not None:
            self.assertEqual(r["exit_code"], exit_code)
        if needle:
            self.assertIn(needle, r["stderr"])
        return r

    def test_m17_error_call(self):
        """M17 'error' raises an exception: exit 1 and the message in stderr"""
        self.assertRuntimeError('main = error "boom"', 1, "boom")

    def test_m18_explicit_exit_code(self):
        """M18 exitWith (ExitFailure 3) keeps the real exit code 3"""
        self.assertRuntimeError("import System.Exit\nmain = exitWith (ExitFailure 3)", 3)

    def test_m19_divide_by_zero(self):
        """M19 integer division by zero"""
        self.assertRuntimeError("main = print (10 `div` (0 :: Int))", 1, "divide by zero")

    def test_m20_head_of_empty_list(self):
        """M20 partial function head on []"""
        self.assertRuntimeError("main = print (head ([] :: [Int]))", 1, "empty list")

    def test_m21_non_exhaustive_patterns(self):
        """M21 non-exhaustive pattern match"""
        self.assertRuntimeError("f :: Int -> String\nf 1 = \"one\"\nmain = putStrLn (f 2)",
                                1, "Non-exhaustive patterns")

    def test_m22_read_past_end_of_stdin(self):
        """M22 getLine with no input: end-of-file error"""
        self.assertRuntimeError("main = getLine >>= putStrLn", 1, "end of file")

    def test_m23_output_before_crash_is_kept(self):
        """M23 stdout written before a crash is returned with the error"""
        r = self.assertRuntimeError('main = putStrLn "step 1" >> error "step 2 failed"', 1, "step 2 failed")
        self.assertEqual(r["stdout"], "step 1\n")


class LimitsAndContractTests(ModuleTestCase):
    def test_m24_infinite_loop_times_out(self):
        """M24 an infinite loop is stopped at the 5 s run limit: timeout, exit_code null"""
        started = time.monotonic()
        r = self.run_haskell("import Control.Monad\nmain = forever (return ())")
        self.assertStatus(r, "timeout")
        self.assertIsNone(r["exit_code"])
        self.assertEqual(r["execution_time_ms"], 5000)
        self.assertLess(time.monotonic() - started, 30, "module must answer within 30 s")

    def test_m25_output_is_capped_at_64kb(self):
        """M25 72 000 characters of output are cut to 64 KB, still success"""
        r = self.run_haskell("main = putStr (replicate 72000 'a')")
        self.assertStatus(r, "success")
        self.assertEqual(len(r["stdout"]), 64 * 1024)

    def test_m26_memory_limit_is_runtime_error(self):
        """M26 exceeding 256 MB is a runtime_error (Docker sandbox only)"""
        if SANDBOX != "docker":
            self.skipTest("local mode does not enforce the memory limit")
        src = ("import qualified Data.Map.Strict as M\n"
               "main = print (M.size (M.fromList [(i, show i) | i <- [1 .. 50000000 :: Int]]))")
        r = self.run_haskell(src)
        self.assertStatus(r, "runtime_error")
        self.assertEqual(r["exit_code"], 137)

    def test_m27_filesystem_is_read_only(self):
        """M27 the submitted program cannot write to its code directory (Docker sandbox only)"""
        if SANDBOX != "docker":
            self.skipTest("local mode does not isolate the filesystem")
        r = self.run_haskell('main = writeFile "/code/pwned.txt" "x" >> putStrLn "wrote"')
        self.assertStatus(r, "runtime_error")
        self.assertIn("Read-only file system", r["stderr"])

    def test_m28_unsupported_language_via_launcher(self):
        """M28 the launcher itself rejects a non-haskell language"""
        proc = run_launcher({"language": "python", "source_code": "print(1)", "stdin": ""})
        self.assertEqual(json.loads(proc.stdout)["status"], "unsupported_language")

    def test_m29_invalid_json_envelope(self):
        """M29 invalid JSON on stdin: internal_error, module still exits 0"""
        proc = run_launcher(raw=b"{not json")
        self.assertEqual(proc.returncode, 0)
        r = json.loads(proc.stdout)
        self.assertEqual(r["status"], "internal_error")
        self.assertIsNone(spec_violation(r), r)

    def test_m30_parallel_requests_and_cleanup(self):
        """M30 6 parallel requests get their own results and leave no containers or temp dirs"""
        before = set(os.listdir(os.environ.get("TMPDIR", "/tmp")))

        def one(i):
            return i, self.run_haskell(f"main = print ({i} * {i} :: Int)")

        with ThreadPoolExecutor(max_workers=6) as pool:
            results = list(pool.map(one, range(1, 7)))
        for i, r in results:
            self.assertStatus(r, "success")
            self.assertEqual(r["stdout"], f"{i * i}\n")
        after = set(os.listdir(os.environ.get("TMPDIR", "/tmp")))
        self.assertEqual([d for d in after - before if d.startswith("mplab-haskell-")], [])
        self.assertEqual(leftover_containers(), [])


if __name__ == "__main__":
    unittest.main()
