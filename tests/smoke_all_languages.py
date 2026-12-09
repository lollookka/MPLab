"""Smoke test: every languages/<lang>/execute echoes stdin back, and reports a
syntax error as compile_error and a crash as runtime_error (API_SPEC §2/§3).

Run from the repo root: python3 tests/smoke_all_languages.py [lang ...]
Needs Docker and each module's image; prints one PASS/FAIL line per language.
"""
import json, os, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ECHO = {
    "c": '#include <stdio.h>\nint main(){char s[64];scanf("%63s",s);printf("%s\\n",s);}',
    "cpp": '#include <iostream>\nint main(){std::string s;std::cin>>s;std::cout<<s<<"\\n";}',
    "java": 'import java.util.*;\npublic class Main{public static void main(String[] a){System.out.println(new Scanner(System.in).next());}}',
    "python": "print(input())",
    "javascript": 'console.log(require("fs").readFileSync(0,"utf8").trim())',
    "go": 'package main\nimport "fmt"\nfunc main(){var s string;fmt.Scan(&s);fmt.Println(s)}',
    "ruby": "puts gets",
    "php": '<?php echo trim(fgets(STDIN)), "\\n";',
    "haskell": "main = getLine >>= putStrLn",
    "prolog": "main :- read_term(user_input, T, []), write(T), nl.",
}
STDIN = {"prolog": "mplab."}
SYNTAX_ERROR = {
    "c": "int main( {", "cpp": "int main( {", "java": "public class Main { void f( }",
    "python": "def f(:", "javascript": "function (", "go": "package main\nfunc main( {",
    "ruby": "def f(", "php": "<?php function (", "haskell": "main = = 1", "prolog": "main :- .",
}
CRASH = {
    "c": "int main(){return 3;}", "cpp": "int main(){return 3;}",
    "java": "public class Main{public static void main(String[] a){throw new RuntimeException(\"x\");}}",
    "python": "raise SystemExit(3)", "javascript": "process.exit(3)",
    "go": 'package main\nimport "os"\nfunc main(){os.Exit(3)}', "ruby": "exit 3",
    "php": "<?php exit(3);", "haskell": 'main = error "x"', "prolog": "main :- X is 1/0, write(X).",
}



def run(lang, source, stdin):
    req = {"language": lang, "source_code": source, "stdin": stdin}
    out = subprocess.run([os.path.join(ROOT, "languages", lang, "execute")], input=json.dumps(req),
                         capture_output=True, text=True, timeout=60).stdout
    return json.loads(out)


failed = 0
for lang in sys.argv[1:] or ECHO:
    checks = [
        ("echo", ECHO[lang], STDIN.get(lang, "mplab\n"),
         lambda r: r["status"] == "success" and r["stdout"].strip() == "mplab"),
        ("syntax", SYNTAX_ERROR[lang], "",
         lambda r: r["status"] == "compile_error" and r["stderr"] and r["exit_code"] is None),
        ("crash", CRASH[lang], "",
         lambda r: r["status"] == "runtime_error" and r["exit_code"] not in (0, None)),
    ]
    for name, source, stdin, ok in checks:
        try:
            resp = run(lang, source, stdin)
            passed = bool(ok(resp))
        except Exception as exc:
            passed, resp = False, repr(exc)
        failed += not passed
        print("PASS" if passed else "FAIL", lang, name, "" if passed else resp)
sys.exit(1 if failed else 0)
