#!/usr/bin/env python3
"""Run every Group 9 Haskell test and write Task E evidence (Member 4).

Run from the repository root:

    python3 languages/haskell/tests/run_task_e.py

Writes to languages/haskell/tests/evidence/:
  environment.txt         tool versions, sandbox mode and git commit
  unittest-results.txt    verbose output of all four test files
  api-samples.md          real request/response pairs through the controller
  cross-group-matrix.md   the same three checks run against every connected language
  group2-integration-check.txt  Group 2's own checker, run for Haskell
  summary.md              pass/fail counts per suite
"""

import datetime
import io
import json
import os
import platform
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import haskell_test_support as support  # noqa: E402

EVIDENCE = os.path.join(HERE, "evidence")
SUITES = [
    ("Member 2 module tests", "test_haskell_module"),
    ("Unit tests (U01-U24)", "test_unit_executor"),
    ("Module integration tests (M01-M30)", "test_integration_module"),
    ("API, Task D and cross-group tests (A, D, X)", "test_api_integration"),
]

SAMPLES = [
    ("Successful execution", 'main :: IO ()\nmain = putStrLn "Hello, MPLab!"', ""),
    ("Standard input", 'main = do\n  name <- getLine\n  putStrLn ("Hello, " ++ name)', "Yuzhe\n"),
    ("Compilation error (type error)", 'main = putStrLn (1 :: Int)', ""),
    ("Runtime error", 'main = print (head ([] :: [Int]))', ""),
    ("Timeout", "import Control.Monad\nmain = forever (return ())", ""),
]

MATRIX_CASES = {
    "c": ('#include <stdio.h>\nint main(){printf("ok");return 0;}', "int main(){return", "int main(){return 7;}"),
    "cpp": ('#include <iostream>\nint main(){std::cout<<"ok";}', "int main(){int x=;}", "int main(){return 7;}"),
    "java": ('public class Main{public static void main(String[] a){System.out.print("ok");}}',
             "public class Main{", 'public class Main{public static void main(String[] a){System.exit(7);}}'),
    "python": ('print("ok", end="")', "def broken(:", "import sys; sys.exit(7)"),
    "javascript": ('process.stdout.write("ok");', "function x({", "process.exit(7);"),
    "go": ('package main\nimport "fmt"\nfunc main(){fmt.Print("ok")}', "package main\nfunc main(){",
           'package main\nimport "os"\nfunc main(){os.Exit(7)}'),
    "ruby": ('print "ok"', "def broken(", "exit 7"),
    "php": ('<?php echo "ok";', "<?php echo ;", "<?php exit(7);"),
    "haskell": ('main = putStr "ok"', "main = (", "import System.Exit\nmain = exitWith (ExitFailure 7)"),
    "prolog": (":- initialization(main).\nmain :- write('ok'), halt.", ":- broken((.",
               ":- initialization(main).\nmain :- halt(7)."),
}


def sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60,
                              cwd=support.REPO_ROOT, check=False).stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"unavailable ({exc})"


def write(name, text):
    with open(os.path.join(EVIDENCE, name), "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def environment():
    if support.SANDBOX == "docker":
        ghc = sh("docker", "run", "--rm", support.executor.DOCKER_IMAGE, "ghc", "--version")
        image = sh("docker", "image", "inspect", "--format", "{{.Id}}", support.executor.DOCKER_IMAGE)
    else:
        ghc, image = sh("ghc", "--version"), "n/a (local mode)"
    lines = [
        f"Date (UTC): {datetime.datetime.now(datetime.timezone.utc):%Y-%m-%d %H:%M:%S}",
        f"Git commit: {sh('git', 'rev-parse', 'HEAD')} ({sh('git', 'rev-parse', '--abbrev-ref', 'HEAD')})",
        f"OS: {platform.platform()}",
        f"Python: {platform.python_version()}",
        f"Sandbox mode: {support.SANDBOX}",
        f"Docker: {sh('docker', '--version')}",
        f"Sandbox image: {support.executor.DOCKER_IMAGE} {image}",
        f"GHC in sandbox: {ghc}",
        f"Controller: {support.find_controller()}",
    ]
    return "\n".join(lines) + "\n"


def run_suites():
    stream = io.StringIO()
    rows = []
    for title, module in SUITES:
        stream.write(f"\n===== {title} ({module}.py) =====\n")
        suite = unittest.defaultTestLoader.loadTestsFromName(module)
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        failed = len(result.failures) + len(result.errors)
        rows.append((title, result.testsRun, result.testsRun - failed - len(result.skipped),
                     failed, len(result.skipped)))
    return stream.getvalue(), rows


def fenced(obj):
    return "```json\n" + json.dumps(obj, indent=2, ensure_ascii=False) + "\n```\n"


def api_samples(controller):
    out = ["# Haskell through `POST /api/execute`: real request and response pairs\n",
           f"Recorded by `run_task_e.py` against the controller on {controller.base}.\n"]
    for title, source, stdin in SAMPLES:
        request = {"language": "haskell", "source_code": source, "stdin": stdin}
        code, body = controller.call("/api/execute", request)
        out.append(f"\n## {title}\n\nRequest:\n\n{fenced(request)}\nResponse (HTTP {code}):\n\n{fenced(body)}")
    return "".join(out)


def matrix(controller):
    _, langs = controller.call("/api/languages")
    out = ["# Cross-group matrix through the shared controller\n\n",
           "Each connected module gets a valid program, invalid code and a program that exits 7.\n",
           "`internal_error` usually means that module's toolchain or Docker image is missing on this host.\n\n",
           "| Language | Connected | Valid program | Invalid code | Exit 7 |\n|---|---|---|---|---|\n"]
    for entry in langs:
        lang = entry["value"]
        if not entry["available"]:
            out.append(f"| {entry['name']} | no | - | - | - |\n")
            continue
        cells = []
        for source, expect in zip(MATRIX_CASES[lang], ("success", "compile_error", "runtime_error")):
            _, body = controller.execute(source, language=lang)
            status = body.get("status") if isinstance(body, dict) else "no JSON"
            mark = "PASS" if status == expect else "FAIL"
            cells.append(f"{mark} `{status}`")
        out.append(f"| {entry['name']} | yes | " + " | ".join(cells) + " |\n")
    return "".join(out)


def main():
    os.makedirs(EVIDENCE, exist_ok=True)
    os.chdir(support.REPO_ROOT)
    write("environment.txt", environment())
    text, rows = run_suites()
    write("unittest-results.txt", text)

    binary = support.find_controller()
    if support.SANDBOX and binary:
        controller = support.Controller(binary).start()
        try:
            write("api-samples.md", api_samples(controller))
            write("cross-group-matrix.md", matrix(controller))
            g2 = subprocess.run(
                [sys.executable, "controller/tests/integration_check.py",
                 "--url", controller.base, "--lang", "haskell"],
                capture_output=True, text=True, timeout=600, check=False,
            )
            write("group2-integration-check.txt",
                  "$ python3 controller/tests/integration_check.py --url <controller> --lang haskell\n\n"
                  + g2.stdout + g2.stderr)
        finally:
            controller.stop()

    total = [sum(r[i] for r in rows) for i in range(1, 5)]
    summary = ["# Task E test summary\n\n", "| Suite | Run | Passed | Failed | Skipped |\n|---|---|---|---|---|\n"]
    summary += [f"| {t} | {n} | {p} | {f} | {s} |\n" for t, n, p, f, s in rows]
    summary.append(f"| **Total** | **{total[0]}** | **{total[1]}** | **{total[2]}** | **{total[3]}** |\n")
    write("summary.md", "".join(summary))
    print("".join(summary))
    return 1 if total[2] else 0


if __name__ == "__main__":
    sys.exit(main())
