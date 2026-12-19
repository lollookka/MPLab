"""MPLab Prolog execution module (Group 10).

Entry point called by languages/prolog/execute. Reads one request on stdin,
prints one response on stdout, exits 0. See README.md.

  mapping.parse_request  -> check the request        (part 2)
  runner.run_prolog      -> run swipl in Docker       (part 1)
  mapping.map_result     -> RunResult to response     (part 2)
"""

import json
import os
import sys

# API_SPEC 7.6: write nothing into the repository, so no __pycache__ here.
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from contract import REQUEST_LIMIT_BYTES  # noqa: E402
import mapping  # noqa: E402
import runner  # noqa: E402


def handle(raw):
    request, early = mapping.parse_request(raw)
    if early is not None:
        return early
    result = runner.run_prolog(request["source_code"], request["stdin"].encode("utf-8"))
    return mapping.map_result(result)


def main():
    try:
        raw = sys.stdin.buffer.read(REQUEST_LIMIT_BYTES + 1)
        reply = handle(raw)
    except Exception as exc:  # the module must always answer with JSON
        reply = mapping.internal_error(f"MPLab prolog module crashed: {type(exc).__name__}: {exc}")
    sys.stdout.write(json.dumps(reply, ensure_ascii=False) + "\n")
    sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
