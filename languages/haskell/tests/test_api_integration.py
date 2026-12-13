"""Task E end-to-end API and cross-group integration tests (Group 9, Member 4).

Starts Group 2's execution controller (controller/, Rust) from the repository
root on a free port and talks to it over HTTP, exactly like Group 3's frontend:

    browser/frontend -> POST /api/execute -> controller -> languages/haskell/execute

Needs a built controller (or cargo, to build it) and the Haskell sandbox.

    python3 -m unittest languages/haskell/tests/test_api_integration.py -v

Test-case IDs: A01-A10 Haskell through the shared API,
D01-D06 Member 3's Task D examples through MPLab,
X01-X03 cross-group checks with other groups' modules.
"""

import glob
import json
import os
import re
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from haskell_test_support import (  # noqa: E402
    EXAMPLES_DIR, SANDBOX, SKIP_REASON, Controller, find_controller, spec_violation,
)

CONTROLLER_BIN = find_controller() if SANDBOX else None

# Expected stdout of Member 3's examples, from languages/haskell/README.md (Task D).
EXPECTED_EXAMPLES = {
    "01_data_types.hs": "== Basic Data Types ==\n21\n19.99\n'A'\n\"Haskell\"\nTrue\n"
                        "== Integer and Floating-Point Division ==\n3\n3.5\n",
    "02_scope_binding.hs": "== Global Binding ==\n10\n== Local Binding ==\n20\n"
                           "== Nested Scope ==\n30\n== Return to Local Scope ==\n20\n",
    "03_type_checking.hs": "== Static Type Checking ==\n30\n== Type Inference ==\n10\n5.0\n",
    "04_recursion.hs": "== Recursive Factorial ==\n1\n120\n"
                       "== Recursive List Summation ==\n15\n0\n",
    "05_higher_order.hs": "== Original List ==\n[1,2,3,4,5]\n== Map: Double Each Element ==\n"
                          "[2,4,6,8,10]\n== Filter: Select Even Numbers ==\n[2,4]\n"
                          "== Fold: Sum All Elements ==\n15\n== Lambda Expression ==\n"
                          "[1,4,9,16,25]\n== Custom Higher-Order Function ==\n11\n",
}

# Minimal programs for other groups' modules, used only if they are connected.
OTHER_LANGUAGES = {
    "c": '#include <stdio.h>\nint main(){printf("ok");return 0;}',
    "cpp": '#include <iostream>\nint main(){std::cout<<"ok";return 0;}',
    "java": 'public class Main{public static void main(String[] a){System.out.print("ok");}}',
    "python": 'print("ok", end="")',
    "javascript": 'process.stdout.write("ok");',
    "go": 'package main\nimport "fmt"\nfunc main(){fmt.Print("ok")}',
    "ruby": 'print "ok"',
    "php": '<?php echo "ok";',
    "prolog": ":- initialization(main).\nmain :- write('ok'), halt.",
}


@unittest.skipUnless(SANDBOX, SKIP_REASON)
@unittest.skipUnless(CONTROLLER_BIN, "controller binary not built and cargo not available")
class ApiTestCase(unittest.TestCase):
    controller = None

    @classmethod
    def setUpClass(cls):
        cls.controller = Controller(CONTROLLER_BIN).start()

    @classmethod
    def tearDownClass(cls):
        if cls.controller:
            cls.controller.stop()

    def execute(self, source, stdin="", language="haskell"):
        code, body = self.controller.execute(source, stdin, language)
        self.assertEqual(code, 200, body)
        self.assertIsNone(spec_violation(body), body)
        return body

    def assertStatus(self, body, status):
        self.assertEqual(body["status"], status, json.dumps(body, ensure_ascii=False)[:600])


class HaskellThroughApiTests(ApiTestCase):
    def test_a01_language_list_shows_haskell_available(self):
        """A01 GET /api/languages lists Haskell as available in spec position 9"""
        code, langs = self.controller.call("/api/languages")
        self.assertEqual(code, 200)
        self.assertEqual(len(langs), 10)
        self.assertEqual(langs[8], {"value": "haskell", "name": "Haskell", "available": True})

    def test_a02_success(self):
        """A02 POST /api/execute runs a Haskell program: success"""
        body = self.execute('main = putStrLn "Hello from Haskell via MPLab"')
        self.assertStatus(body, "success")
        self.assertEqual(body["stdout"], "Hello from Haskell via MPLab\n")

    def test_a03_stdin(self):
        """A03 stdin in the API request reaches the Haskell program"""
        body = self.execute("main = getContents >>= putStr . map succ", "HAL")
        self.assertStatus(body, "success")
        self.assertEqual(body["stdout"], "IBM")

    def test_a04_compile_error(self):
        """A04 invalid code returns compile_error with GHC's diagnostics"""
        body = self.execute('main = putStrLn (length "x")')
        self.assertStatus(body, "compile_error")
        self.assertIn("Main.hs:1:", body["stderr"])

    def test_a05_runtime_error(self):
        """A05 runtime exception returns runtime_error with the real exit code"""
        body = self.execute("main = print (1 `div` (0 :: Int))")
        self.assertStatus(body, "runtime_error")
        self.assertEqual(body["exit_code"], 1)
        self.assertIn("divide by zero", body["stderr"])

    def test_a06_timeout(self):
        """A06 an endless loop returns timeout through the API"""
        body = self.execute("import Control.Monad\nmain = forever (return ())")
        self.assertStatus(body, "timeout")
        self.assertEqual(body["execution_time_ms"], 5000)

    def test_a07_wrong_case_language_is_unsupported(self):
        """A07 'Haskell' (wrong case) is unsupported_language, decided by the controller"""
        body = self.execute('main = putStrLn "x"', language="Haskell")
        self.assertStatus(body, "unsupported_language")

    def test_a08_stdin_field_is_optional(self):
        """A08 a request without the stdin field is accepted (API_SPEC section 1)"""
        code, body = self.controller.call(
            "/api/execute", {"language": "haskell", "source_code": "main = print 7"})
        self.assertEqual(code, 200)
        self.assertStatus(body, "success")
        self.assertEqual(body["stdout"], "7\n")

    def test_a09_malformed_http_requests(self):
        """A09 malformed JSON or missing source_code returns HTTP 400 with the 5 spec fields"""
        for raw in (b"{oops", json.dumps({"language": "haskell"}).encode()):
            with self.subTest(raw=raw):
                code, body = self.controller.call("/api/execute", raw=raw)
                self.assertEqual(code, 400)
                self.assertEqual(set(body), {"status", "stdout", "stderr",
                                             "exit_code", "execution_time_ms"})

    def test_a10_parallel_haskell_requests(self):
        """A10 8 concurrent Haskell requests through the controller all succeed independently"""
        def one(i):
            return i, self.execute(f"main = print (product [1..{i}] :: Integer)")

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(one, range(1, 9)))
        factorial = 1
        for i, body in results:
            factorial *= i
            self.assertStatus(body, "success")
            self.assertEqual(body["stdout"], f"{factorial}\n")


class TaskDExamplesThroughMPLabTests(ApiTestCase):
    def test_d01_to_d05_examples_produce_documented_output(self):
        """D01-D05 the five Task D concept examples run through MPLab with the documented output"""
        files = sorted(glob.glob(os.path.join(EXAMPLES_DIR, "*.hs")))
        self.assertEqual([os.path.basename(f) for f in files], sorted(EXPECTED_EXAMPLES))
        for path in files:
            name = os.path.basename(path)
            with self.subTest(example=name):
                with open(path, encoding="utf-8") as handle:
                    body = self.execute(handle.read())
                self.assertStatus(body, "success")
                self.assertEqual(body["stdout"], EXPECTED_EXAMPLES[name])

    def test_d06_type_checking_example_rejects_invalid_call(self):
        """D06 un-commenting the invalid call in 03_type_checking.hs gives compile_error"""
        with open(os.path.join(EXAMPLES_DIR, "03_type_checking.hs"), encoding="utf-8") as handle:
            source = handle.read()
        enabled, count = re.subn(r"^(\s*)--\s*(print \(add .*)$", r"\1\2", source, flags=re.M)
        if count == 0:
            self.skipTest("no commented-out invalid call found in 03_type_checking.hs")
        body = self.execute(enabled)
        self.assertStatus(body, "compile_error")


class CrossGroupTests(ApiTestCase):
    def available_languages(self):
        _, langs = self.controller.call("/api/languages")
        return [entry["value"] for entry in langs if entry["available"]]

    def test_x01_all_connected_modules_answer_alongside_haskell(self):
        """X01 every other connected language module also answers through the same API"""
        others = [lang for lang in self.available_languages() if lang != "haskell"]
        if not others:
            self.skipTest("no other language module connected")
        for lang in others:
            with self.subTest(language=lang):
                code, body = self.controller.execute(OTHER_LANGUAGES[lang], language=lang)
                self.assertEqual(code, 200)
                self.assertIsNone(spec_violation(body), body)
                # Some hosts lack other groups' toolchains; then internal_error is acceptable.
                self.assertIn(body["status"], ("success", "internal_error"), body)
                if body["status"] == "success":
                    self.assertEqual(body["stdout"], "ok")

    def test_x02_mixed_language_load(self):
        """X02 Haskell and another language run at the same time without mixing results"""
        others = [lang for lang in self.available_languages() if lang not in ("haskell",)]
        if not others:
            self.skipTest("no other language module connected")
        other = "python" if "python" in others else others[0]
        jobs = [("haskell", 'main = putStr "ok"')] * 3 + [(other, OTHER_LANGUAGES[other])] * 3

        def one(job):
            lang, src = job
            return lang, self.controller.execute(src, language=lang)

        with ThreadPoolExecutor(max_workers=6) as pool:
            for lang, (code, body) in pool.map(one, jobs):
                with self.subTest(language=lang):
                    self.assertEqual(code, 200)
                    self.assertIsNone(spec_violation(body), body)
                    if lang == "haskell":
                        self.assertStatus(body, "success")
                        self.assertEqual(body["stdout"], "ok")

    def test_x03_frontend_contract_for_haskell_errors(self):
        """X03 error responses carry what the shared frontend displays (status, stderr, exit code)"""
        for source, status in (("main = (", "compile_error"), ('main = error "x"', "runtime_error")):
            with self.subTest(status=status):
                body = self.execute(source)
                self.assertStatus(body, status)
                self.assertTrue(body["stderr"].strip(), "frontend needs a message to show")


if __name__ == "__main__":
    unittest.main()
