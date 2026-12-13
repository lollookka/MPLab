"""MPLab C execution module (Group 1).

The controller runs languages/c/execute, which starts this file. It reads one
JSON request from standard input, checks it, asks runner.py to compile and run
the C code, and prints one JSON response in the API_SPEC Section 2 format.

Owner of this file: Malak (request check and response).
Owner of runner.py: Mohammed (compile and run).
"""

import json
import sys

# API_SPEC Section 4: the run time limit. A timeout reports this as the run time.
RUN_LIMIT_MS = 5000


def make_response(status, stdout="", stderr="", exit_code=None, execution_time_ms=None):
    """Build a response with the five fields from API_SPEC Section 2."""
    return {
        "status": status,
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": exit_code,
        "execution_time_ms": execution_time_ms,
    }


def check_request(request):
    """Return None if the request is fine, otherwise an error response."""
    if not isinstance(request, dict):
        return make_response("internal_error", stderr="C module: the request must be a JSON object")

    # Language is checked first: a wrong language is unsupported_language (API_SPEC Section 4).
    if request.get("language") != "c":
        return make_response("unsupported_language", stderr="C module: only the language \"c\" is accepted")

    if not isinstance(request.get("source_code"), str):
        return make_response("internal_error", stderr="C module: source_code must be text")

    if not isinstance(request.get("stdin", ""), str):
        return make_response("internal_error", stderr="C module: stdin must be text")

    return None


def build_response(result):
    """Turn the dictionary from run_c into the API response (API_SPEC Section 3)."""
    if not result["compiled"]:
        return make_response("compile_error", stderr=result["compile_errors"])

    if result["timed_out"]:
        return make_response(
            "timeout",
            stdout=result["stdout"],
            stderr=result["stderr"],
            exit_code=None,
            execution_time_ms=RUN_LIMIT_MS,
        )

    if result["exit_code"] == 0:
        status = "success"
    else:
        status = "runtime_error"

    return make_response(
        status,
        stdout=result["stdout"],
        stderr=result["stderr"],
        exit_code=result["exit_code"],
        execution_time_ms=result["time_ms"],
    )


def handle(request):
    """Check the request, run the code, and return the response."""
    error = check_request(request)
    if error is not None:
        return error

    try:
        from runner import run_c  # Mohammed's part, in the same folder
        result = run_c(request["source_code"], request.get("stdin", ""))
        return build_response(result)
    except Exception as exc:
        # Anything that is not the student's fault (gcc missing, Docker down, a bug in the module).
        return make_response("internal_error", stderr="C module error: %s" % exc)


def main():
    try:
        request = json.load(sys.stdin)
    except ValueError:
        request = None

    response = handle(request)
    sys.stdout.write(json.dumps(response) + "\n")


if __name__ == "__main__":
    main()