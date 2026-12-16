import json
import sys

statuses = [
    "success",
    "compile_error",
    "runtime_error",
    "timeout",
    "unsupported_language",
    "internal_error"
]

fields = [
    "status",
    "stdout",
    "stderr",
    "exit_code",
    "execution_time_ms"
]


def check_response(response):
    if not isinstance(response, dict):
        print("Invalid response")
        return False

    for field in fields:
        if field not in response:
            print("Missing field:", field)
            return False

    if response["status"] not in statuses:
        print("Invalid status")
        return False

    if not isinstance(response["stdout"], str):
        print("Invalid stdout")
        return False

    if not isinstance(response["stderr"], str):
        print("Invalid stderr")
        return False

    status = response["status"]
    exit_code = response["exit_code"]
    time_ms = response["execution_time_ms"]

    if status in ["success", "runtime_error"]:
        if type(exit_code) is not int:
            return False

        if type(time_ms) not in [int, float] or time_ms < 0:
            return False

        if status == "success" and exit_code != 0:
            return False

        if status == "runtime_error" and exit_code == 0:
            return False

    elif status == "timeout":
        if exit_code is not None:
            return False

        if type(time_ms) not in [int, float] or time_ms != 5000:
            return False

    else:
        if exit_code is not None or time_ms is not None:
            return False

    return True


def main():
    try:
        response = json.load(sys.stdin)

        if check_response(response):
            print("API Check: PASS")
            sys.exit(0)
        else:
            print("API Check: FAIL")
            sys.exit(1)

    except ValueError:
        print("Invalid JSON")
        sys.exit(1)


if __name__ == "__main__":
    main()
