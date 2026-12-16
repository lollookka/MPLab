import json
import subprocess
import os
import sys
from api_checker import check_response

passed = 0
failed = 0


def test_case(name, code, expected, language="c",
              stdin="", missing_docker=False, command=None):

    global passed, failed

    request = {
        "language": language,
        "source_code": code,
        "stdin": stdin
    }

    env = os.environ.copy()
    if command is None:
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

    try:
        response = json.loads(result.stdout)
    except json.JSONDecodeError:
        print(name + ": FAIL - Invalid JSON")
        failed += 1
        return

    if check_response(response) and all(response.get(key) == value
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


test_case(
    "TC11 - Network restriction",
    """
#include <stdio.h>
#include <errno.h>
#include <unistd.h>
#include <arpa/inet.h>
#include <sys/socket.h>

int main() {
    int fd = socket(AF_INET, SOCK_STREAM, 0);
    if (fd < 0) return 2;

    struct sockaddr_in addr = {0};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(80);
    inet_pton(AF_INET, "192.0.2.1", &addr.sin_addr);

    int result = connect(fd, (struct sockaddr *)&addr, sizeof(addr));
    int error = errno;
    close(fd);

    if (result == -1 && error == ENETUNREACH) {
        fputs("Network blocked", stderr);
        return 1;
    }

    return 2;
}
""",
    {"status": "runtime_error", "exit_code": 1,
     "stderr": "Network blocked"}
)

slow_compile = """
import sys
sys.path.insert(0, "languages/c")

import runner
import executor

original = runner._sandbox_cmd

def slow_command(name, workdir, writable, limit_s, inner_cmd):
    if inner_cmd[0] == "gcc":
        inner_cmd = ["sleep", "12"]

    return original(name, workdir, writable, limit_s, inner_cmd)

runner._sandbox_cmd = slow_command
executor.main()
"""

test_case(
    "TC12 - Compilation timeout",
    'int main(){return 0;}',
    {"status": "compile_error",
     "stderr": "compilation timed out after 10 seconds",
     "exit_code": None},
    command=[sys.executable, "-c", slow_compile]
)

test_case(
    "TC13 - Invalid source code type",
    123,
    {"status": "internal_error", "exit_code": None}
)

print("\nTest Results")
print("Passed:", passed)
print("Failed:", failed)

sys.exit(1 if failed else 0)
