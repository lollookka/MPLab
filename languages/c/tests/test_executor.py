import json
import subprocess
import os
import sys

passed = 0
failed = 0


def test_case(name, code, expected, language="c",
              stdin="", missing_docker=False):

    global passed, failed

    request = {
        "language": language,
        "source_code": code,
        "stdin": stdin
    }

    env = os.environ.copy()
    command = ["languages/c/execute"]

    if missing_docker:
        env["PATH"] = "/nonexistent"
        command = [sys.executable, "languages/c/executor.py"]

    result = subprocess.run(
        command,
        input=json.dumps(request),
        text=True,
        capture_output=True,
        env=env,
        timeout=30
    )

    response = json.loads(result.stdout)

    if all(response.get(key) == value
           for key, value in expected.items()):
        print(name + ": PASS")
        passed += 1
    else:
        print(name + ": FAIL")
        print(response)
        failed += 1


test_case(
    "TC01 - Valid code",
    '#include <stdio.h>\nint main(){printf("Hello MPLab");return 0;}',
    {"status": "success", "stdout": "Hello MPLab", "exit_code": 0}
)

test_case(
    "TC02 - Compile error",
    '#include <stdio.h>\nint main(){printf("Hello") return 0;}',
    {"status": "compile_error", "exit_code": None}
)

test_case(
    "TC03 - Runtime error",
    '#include <stdlib.h>\nint main(){abort();return 0;}',
    {"status": "runtime_error", "exit_code": 134}
)

test_case(
    "TC04 - Timeout",
    'int main(){while(1){}}',
    {"status": "timeout", "execution_time_ms": 5000, "exit_code": None}
)

test_case(
    "TC05 - Invalid language",
    'int main(){return 0;}',
    {"status": "unsupported_language"},
    language="invalid"
)

test_case(
    "TC06 - Internal error",
    'int main(){return 0;}',
    {"status": "internal_error"},
    missing_docker=True
)

test_case(
    "TC07 - Standard input",
    '#include <stdio.h>\nint main(){int a,b;scanf("%d %d",&a,&b);printf("%d",a+b);return 0;}',
    {"status": "success", "stdout": "30"},
    stdin="10 20\n"
)

test_case(
    "TC08 - Non-zero exit",
    'int main(){return 3;}',
    {"status": "runtime_error", "exit_code": 3}
)

test_case(
    "TC09 - Output limit",
    '#include <stdio.h>\nint main(){for(int i=0;i<70000;i++)putchar(65);return 0;}',
    {"status": "success", "stdout": "A" * 65536}
)

test_case(
    "TC10 - Memory limit",
    '#include <stdlib.h>\nint main(){volatile char *p=malloc(300*1024*1024);if(!p)return 1;for(int i=0;i<300*1024*1024;i+=4096)p[i]=1;return 0;}',
    {"status": "runtime_error", "exit_code": 137}
)

print("\nTest Results")
print("Passed:", passed)
print("Failed:", failed)

sys.exit(1 if failed else 0)
