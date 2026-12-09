"""Smoke test: every languages/<lang>/execute echoes stdin back (API_SPEC §2).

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

failed = 0
for lang in sys.argv[1:] or ECHO:
    req = {"language": lang, "source_code": ECHO[lang], "stdin": STDIN.get(lang, "mplab\n")}
    try:
        out = subprocess.run([os.path.join(ROOT, "languages", lang, "execute")], input=json.dumps(req),
                             capture_output=True, text=True, timeout=60).stdout
        resp = json.loads(out)
        ok = resp["status"] == "success" and resp["stdout"].strip() == "mplab"
    except Exception as exc:
        ok, resp = False, repr(exc)
    failed += not ok
    print("PASS" if ok else "FAIL", lang, "" if ok else resp)
sys.exit(1 if failed else 0)
