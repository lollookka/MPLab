#!/usr/bin/env python3
"""Live integration check for the MPLab execution controller (Tasks 4.4, 4.5, 5.1, 5.2).

Python 3 stdlib only. Starts mplab-controller automatically on an ephemeral port
unless --url is given, validates GET /api/languages, frontend CORS/fallback
contracts, every connected language module, and concurrent execution.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

EXPECTED_ORDER = [
    "c", "cpp", "java", "python", "javascript",
    "go", "ruby", "php", "haskell", "prolog",
]
SPEC_FIELDS = {"status", "stdout", "stderr", "exit_code", "execution_time_ms"}
OUTPUT_LIMIT_BYTES = 64 * 1024

SNIPPETS = {
    "c": {
        "success": '#include <stdio.h>\nint main(){printf("ok");return 0;}',
        "stdin": '#include <stdio.h>\nint main(){char b[64];if(scanf("%63s",b)==1)printf("%s",b);return 0;}',
        "compile_error": "int main(){return",
        "runtime_error": "int main(){return 7;}",
        "timeout": "int main(){for(;;){}return 0;}",
        "output_cap": '#include <stdio.h>\nint main(){for(int i=0;i<72000;i++)putchar(\'a\');return 0;}',
    },
    "cpp": {
        "success": '#include <iostream>\nint main(){std::cout<<"ok";return 0;}',
        "stdin": '#include <iostream>\n#include <string>\nint main(){std::string s;if(std::cin>>s)std::cout<<s;return 0;}',
        "compile_error": "int main(){int x=;}",
        "runtime_error": '#include <stdexcept>\nint main(){throw std::runtime_error("boom");}',
        "timeout": "int main(){while(true){}}",
        "output_cap": '#include <iostream>\n#include <string>\nint main(){std::cout<<std::string(72000,\'a\');return 0;}',
    },
    "java": {
        "success": 'public class Main{public static void main(String[] a){System.out.print("ok");}}',
        "stdin": 'import java.util.*;public class Main{public static void main(String[] a){Scanner s=new Scanner(System.in);if(s.hasNext())System.out.print(s.next());}}',
        "compile_error": "public class Main{public static void main(String[] a){int x=}}",
        "runtime_error": 'public class Main{public static void main(String[] a){throw new RuntimeException("boom");}}',
        "timeout": "public class Main{public static void main(String[] a){while(true){}}}",
        "output_cap": 'public class Main{public static void main(String[] a){System.out.print("a".repeat(72000));}}',
    },
    "python": {
        "success": 'print("ok", end="")',
        "stdin": 'import sys\nprint(sys.stdin.read().strip(), end="")',
        "compile_error": "def broken(:",
        "runtime_error": 'raise RuntimeError("boom")',
        "timeout": "while True:\n    pass",
        "output_cap": 'print("a" * 72000, end="")',
    },
    "javascript": {
        "success": 'process.stdout.write("ok");',
        "stdin": 'const fs=require("fs");process.stdout.write(fs.readFileSync(0,"utf8").trim());',
        "compile_error": "function x({",
        "runtime_error": 'throw new Error("boom");',
        "timeout": "while(true){}",
        "output_cap": 'process.stdout.write("a".repeat(72000));',
    },
    "go": {
        "success": 'package main\nimport "fmt"\nfunc main(){fmt.Print("ok")}',
        "stdin": 'package main\nimport ("fmt";"io";"os";"strings")\nfunc main(){b,_:=io.ReadAll(os.Stdin);fmt.Print(strings.TrimSpace(string(b)))}',
        "compile_error": "package main\nfunc main(){",
        "runtime_error": 'package main\nfunc main(){panic("boom")}',
        "timeout": "package main\nfunc main(){for{}}",
        "output_cap": 'package main\nimport ("fmt";"strings")\nfunc main(){fmt.Print(strings.Repeat("a",72000))}',
    },
    "ruby": {
        "success": 'print "ok"',
        "stdin": "print STDIN.read.strip",
        "compile_error": "def broken(",
        "runtime_error": 'raise "boom"',
        "timeout": "loop {}",
        "output_cap": 'print "a" * 72000',
    },
    "php": {
        "success": '<?php echo "ok";',
        "stdin": '<?php echo trim(stream_get_contents(STDIN));',
        "compile_error": '<?php echo ;',
        "runtime_error": '<?php exit(7);',
        "timeout": '<?php while (true) {}',
        "output_cap": '<?php echo str_repeat("a", 72000);',
    },
    "haskell": {
        "success": 'main = putStr "ok"',
        "stdin": 'main = getLine >>= putStr',
        "compile_error": "main = (",
        "runtime_error": 'main = error "boom"',
        "timeout": "main = let go n = n `seq` go (n + 1 :: Int) in print (go 0)",
        "output_cap": 'main = putStr (replicate 72000 \'a\')',
    },
    "prolog": {
        "success": ":- initialization(main).\nmain :- write('ok'), halt.",
        "stdin": ":- initialization(main).\nmain :- read_string(user_input, _, S), write(S), halt.",
        "compile_error": ":- broken((.",
        "runtime_error": ":- initialization(main).\nmain :- halt(7).",
        "timeout": ":- initialization(main).\nloop :- loop.\nmain :- loop.",
        "output_cap": ":- initialization(main).\nmain :- forall(between(1, 72000, _), put_char('a')), halt.",
    },
}


def repo_root():
    return Path(__file__).resolve().parents[2]


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def http_call(url, method="GET", body=None, headers=None, timeout_s=65):
    """Send an HTTP request and return (status_code, headers_lower, parsed_json_or_None)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req_headers = dict(headers or {})
    if data is not None and "Content-Type" not in req_headers:
        req_headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read()
            code = resp.status
            hdrs = {k.lower(): v for k, v in resp.headers.items()}
    except urllib.error.HTTPError as err:
        with err:
            raw = err.read()
            code = err.code
            hdrs = {k.lower(): v for k, v in err.headers.items()}
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return 0, {}, {"_transport_error": str(exc)}
    try:
        parsed = json.loads(raw.decode("utf-8")) if raw else None
    except Exception:
        parsed = None
    return code, hdrs, parsed


def is_num(val):
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def validate_spec_response(body):
    """Return None if body satisfies API_SPEC §2/§3, else an error message."""
    if not isinstance(body, dict):
        return f"expected JSON object, got {type(body).__name__}"
    missing = SPEC_FIELDS - set(body.keys())
    if missing:
        return f"missing fields: {sorted(missing)}"
    status = body.get("status")
    if not isinstance(body.get("stdout"), str) or not isinstance(body.get("stderr"), str):
        return "stdout and stderr must be strings"
    exit_code, exec_ms = body.get("exit_code"), body.get("execution_time_ms")
    if status == "success":
        if exit_code != 0 or not is_num(exec_ms):
            return f"success requires exit_code=0 and numeric execution_time_ms (got {exit_code}, {exec_ms})"
    elif status == "runtime_error":
        if not isinstance(exit_code, int) or isinstance(exit_code, bool) or exit_code == 0 or not is_num(exec_ms):
            return f"runtime_error requires non-zero int exit_code and numeric execution_time_ms (got {exit_code}, {exec_ms})"
    elif status == "timeout":
        if exit_code is not None or not is_num(exec_ms):
            return f"timeout requires exit_code=null and numeric execution_time_ms (got {exit_code}, {exec_ms})"
    elif status in ("compile_error", "unsupported_language", "internal_error"):
        if exit_code is not None or exec_ms is not None:
            return f"{status} requires null exit_code and execution_time_ms (got {exit_code}, {exec_ms})"
    else:
        return f"unknown status {status!r}"
    return None


def find_or_build_controller(root):
    for rel in ("controller/target/release/mplab-controller", "controller/target/debug/mplab-controller"):
        p = root / rel
        if p.is_file() and os.access(p, os.X_OK):
            return p
    subprocess.run(
        ["cargo", "build", "--manifest-path", str(root / "controller" / "Cargo.toml")],
        check=True,
    )
    return root / "controller/target/debug/mplab-controller"


def stop_process(proc):
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait(timeout=5)


def start_controller(root):
    bin_path = find_or_build_controller(root)
    port = free_port()
    env = os.environ.copy()
    env["MPLAB_ROOT"] = str(root)
    env["MPLAB_PORT"] = str(port)
    # Use a temp file instead of a pipe so controller request logs cannot fill a 64 KB pipe buffer.
    with tempfile.TemporaryFile() as stderr_file:
        proc = subprocess.Popen(
            [str(bin_path)],
            cwd=str(root),
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=stderr_file,
        )
        base = f"http://127.0.0.1:{port}"
        deadline = time.monotonic() + 10.0
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                stderr_file.seek(0)
                err = stderr_file.read().decode("utf-8", errors="replace")
                raise RuntimeError(f"controller exited early ({proc.returncode}): {err}")
            code, _, _ = http_call(f"{base}/api/languages", timeout_s=1)
            if code == 200:
                return proc, base
            time.sleep(0.1)
        stop_process(proc)
        raise RuntimeError("controller did not become ready within 10s")


def run_checks(base, selected_langs, concurrency, skip_slow):
    results = []

    def record(name, status, detail=""):
        results.append({"check": name, "status": status, "detail": detail})

    # 1. GET /api/languages (Task 5.1)
    code, hdrs, langs = http_call(f"{base}/api/languages", timeout_s=10)
    if code != 200 or not isinstance(langs, list):
        record("GET /api/languages", "FAIL", f"http={code}, body={langs!r}")
        return results
    valid_items = all(
        isinstance(item, dict) and isinstance(item.get("name"), str) and isinstance(item.get("available"), bool)
        for item in langs
    )
    values = [item.get("value") for item in langs] if valid_items else []
    if not valid_items or values != EXPECTED_ORDER:
        record("GET /api/languages", "FAIL", f"invalid shape or order: {langs!r}")
    elif hdrs.get("access-control-allow-origin") != "*":
        record("GET /api/languages", "FAIL", f"missing CORS header: {hdrs}")
    else:
        avail = [item["value"] for item in langs if item["available"]]
        record("GET /api/languages", "PASS", f"10 languages in spec order; available={avail}")

    # 2. Frontend compatibility (Task 4.4)
    p_code, p_hdrs, _ = http_call(
        f"{base}/api/execute",
        method="OPTIONS",
        headers={
            "Origin": "http://127.0.0.1:5500",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
        timeout_s=5,
    )
    if 200 <= p_code < 300 and p_hdrs.get("access-control-allow-origin") == "*":
        record("OPTIONS /api/execute (CORS preflight)", "PASS")
    else:
        record("OPTIONS /api/execute (CORS preflight)", "FAIL", f"http={p_code}, headers={p_hdrs}")

    ex_code, ex_hdrs, ex_body = http_call(f"{base}/api/examples/cpp", timeout_s=5)
    ex_err = validate_spec_response(ex_body)
    if ex_code == 404 and not ex_err and ex_body["status"] == "internal_error" and ex_hdrs.get("access-control-allow-origin") == "*":
        record("GET /api/examples/cpp (404 fallback)", "PASS")
    else:
        record("GET /api/examples/cpp (404 fallback)", "FAIL", f"http={ex_code}, err={ex_err}, body={ex_body}")

    u_code, _, u_body = http_call(f"{base}/api/execute", method="POST", body={"language": "rust", "source_code": ""}, timeout_s=10)
    u_err = validate_spec_response(u_body)
    if u_code == 200 and not u_err and u_body["status"] == "unsupported_language":
        record("POST /api/execute (unsupported_language)", "PASS")
    else:
        record("POST /api/execute (unsupported_language)", "FAIL", f"http={u_code}, err={u_err}, body={u_body}")

    # 3. Per-language contract checks (Tasks 4.5, 5.2)
    available_map = {item["value"]: bool(item.get("available")) for item in langs}
    targets = selected_langs if selected_langs else EXPECTED_ORDER
    active = []
    for lang in targets:
        if lang not in SNIPPETS:
            record(f"lang:{lang}", "FAIL", "unknown language")
            continue
        if not available_map.get(lang, False):
            record(f"lang:{lang}", "SKIP", "not connected")
            continue
        active.append(lang)
        cases = [("success", "ok"), ("stdin", "ping"), ("compile_error", None), ("runtime_error", None), ("output_cap", None)]
        if not skip_slow:
            cases.append(("timeout", None))
        for case_name, expected_sub in cases:
            stdin_val = "ping\n" if case_name == "stdin" else ""
            c_code, _, c_body = http_call(
                f"{base}/api/execute",
                method="POST",
                body={"language": lang, "source_code": SNIPPETS[lang][case_name], "stdin": stdin_val},
                timeout_s=65,
            )
            err = validate_spec_response(c_body)
            if err:
                record(f"{lang}:{case_name}", "FAIL", f"http={c_code}, {err}, body={c_body}")
                continue
            expected_status = "success" if case_name in ("success", "stdin", "output_cap") else case_name
            if c_code != 200 or c_body["status"] != expected_status:
                record(f"{lang}:{case_name}", "FAIL", f"http={c_code}, expected {expected_status}, got {c_body}")
                continue
            if expected_sub and expected_sub not in c_body["stdout"]:
                record(f"{lang}:{case_name}", "FAIL", f"expected {expected_sub!r} in stdout={c_body['stdout']!r}")
                continue
            if case_name == "output_cap":
                out_bytes = len(c_body["stdout"].encode("utf-8"))
                if out_bytes == 0 or out_bytes > OUTPUT_LIMIT_BYTES:
                    record(f"{lang}:{case_name}", "FAIL", f"stdout bytes={out_bytes}, limit={OUTPUT_LIMIT_BYTES}")
                    continue
            record(f"{lang}:{case_name}", "PASS", f"{c_body['execution_time_ms']} ms")

    # 4. Concurrent execution check
    if active and concurrency > 0:
        def one(idx):
            lang = active[idx % len(active)]
            return http_call(
                f"{base}/api/execute",
                method="POST",
                body={"language": lang, "source_code": SNIPPETS[lang]["success"], "stdin": ""},
                timeout_s=65,
            )

        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            outcomes = list(pool.map(one, range(concurrency)))
        bad = []
        for idx, (c_code, _, c_body) in enumerate(outcomes):
            err = validate_spec_response(c_body)
            ok_http = (c_code == 200 and c_body and c_body["status"] == "success") or (
                c_code == 503 and c_body and c_body["status"] == "internal_error"
            )
            if err or not ok_http:
                bad.append((idx, c_code, err, c_body))
        if bad:
            record(f"concurrency ({concurrency} parallel)", "FAIL", str(bad[0]))
        else:
            record(f"concurrency ({concurrency} parallel)", "PASS", f"across {active}")

    return results


def main():
    parser = argparse.ArgumentParser(description="Run live MPLab controller integration checks.")
    parser.add_argument("--url", help="Base URL of a running controller (e.g. http://127.0.0.1:8000)")
    parser.add_argument("--lang", nargs="+", help="Specific language(s) to test (default: all available)")
    parser.add_argument("--concurrency", type=int, default=4, help="Parallel success requests (default: 4)")
    parser.add_argument("--skip-slow", action="store_true", help="Skip the 5 s timeout test case")
    parser.add_argument("--json", action="store_true", help="Emit JSON summary")
    args = parser.parse_args()

    proc = None
    try:
        if args.url:
            base = args.url.rstrip("/")
        else:
            proc, base = start_controller(repo_root())
        results = run_checks(base, args.lang, args.concurrency, args.skip_slow)
    finally:
        if proc is not None:
            stop_process(proc)

    passed = sum(1 for r in results if r["status"] == "PASS")
    skipped = sum(1 for r in results if r["status"] == "SKIP")
    failed = sum(1 for r in results if r["status"] == "FAIL")
    if args.json:
        print(json.dumps({"passed": passed, "skipped": skipped, "failed": failed, "results": results}, indent=2))
    else:
        for r in results:
            suffix = f" - {r['detail']}" if r["detail"] else ""
            print(f"[{r['status']}] {r['check']}{suffix}")
        print(f"Summary: {passed} passed, {skipped} skipped, {failed} failed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
