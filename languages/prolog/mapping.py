"""Part 2: result mapping.

Checks the request, and turns the runner's RunResult into the API_SPEC
Section 2 response with a Section 3 status. Pure functions: no Docker, no
files, so every rule here can be unit tested on its own.
"""

import codecs
import json
import re

from contract import (
    CONTAINER_SOURCE_PATH,
    IMAGE_BUILD_COMMAND,
    LANGUAGE,
    NO_MAIN_EXIT_CODE,
    NO_MAIN_MARKER,
    OUTPUT_LIMIT_BYTES,
    REQUEST_LIMIT_BYTES,
    RUN_LIMIT_S,
    SOURCE_LIMIT_BYTES,
)

MALFORMED = "MPLab prolog module: malformed request"
TRUNCATED_NOTE = "[MPLab: output cut off at 64 KB]"
GOAL_FAILED_NOTE = "Goal failed: main/0 has no solution (or the program called halt(1))."
INIT_FAILED_NOTE = "Goal failed: the initialization(main) goal has no solution."
MEMORY_NOTE = "MPLab: killed for going over the 256 MB memory limit."

# A syntax error while loading the file. swipl keeps loading after it and
# can still run main, so the exit code alone is not enough. The path anchor
# keeps a syntax error from read/1 on stdin (a runtime problem) out of this.
_LOAD_SYNTAX_ERROR = re.compile(re.escape(CONTAINER_SOURCE_PATH) + r":\d+:\d+: Syntax error")
_INIT_GOAL_FAILED = re.compile(re.escape(CONTAINER_SOURCE_PATH) + r":\d+: Initialization goal failed")
_THREAD_TAG = re.compile(r"^(ERROR|Warning): \[Thread main\] ", re.MULTILINE)
_HALT_STATUS_LINE = re.compile(r"^Warning: Halting with status \d+ due to .*\n?", re.MULTILINE)
_NO_MAIN_LINE = re.compile(r"^" + re.escape(NO_MAIN_MARKER) + r".*\n?", re.MULTILINE)


def response(status, stdout="", stderr="", exit_code=None, execution_time_ms=None):
    return {
        "status": status,
        "stdout": stdout,
        "stderr": stderr,
        "exit_code": exit_code,
        "execution_time_ms": execution_time_ms,
    }


def internal_error(message):
    return response("internal_error", stderr=message)


# ---------------------------------------------------------------- request

def parse_request(raw):
    """raw: the bytes read from stdin (read at most REQUEST_LIMIT_BYTES + 1).

    Returns (request, None) when the run should go ahead, or
    (None, response) when the module should answer straight away.
    """
    if len(raw) > REQUEST_LIMIT_BYTES:
        return None, internal_error(MALFORMED + ": request is larger than 1 MB")
    try:
        request = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None, internal_error(MALFORMED + ": not valid JSON")
    if not isinstance(request, dict):
        return None, internal_error(MALFORMED + ": expected a JSON object")
    language = request.get("language")
    source = request.get("source_code")
    stdin = request.get("stdin", "")
    if not isinstance(language, str) or not isinstance(source, str) or not isinstance(stdin, str):
        return None, internal_error(MALFORMED + ": language, source_code and stdin must be strings")
    if language != LANGUAGE:
        return None, response("unsupported_language")
    try:
        source_size = len(source.encode("utf-8"))
        stdin.encode("utf-8")
    except UnicodeEncodeError:
        return None, internal_error(MALFORMED + ": invalid Unicode")
    if source_size > SOURCE_LIMIT_BYTES:
        return None, response("compile_error", stderr="source_code is larger than 64 KB")
    return {"language": language, "source_code": source, "stdin": stdin}, None


# ---------------------------------------------------------------- output

def clip_text(data):
    """Decode bytes as UTF-8 and keep at most OUTPUT_LIMIT_BYTES, without
    cutting a character in half."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    # final=False leaves a half-written last character out instead of
    # turning it into a replacement mark.
    text = codecs.getincrementaldecoder("utf-8")("replace").decode(data, final=False)
    kept, size = [], 0
    for char in text:
        size += len(char.encode("utf-8"))
        if size > OUTPUT_LIMIT_BYTES:
            break
        kept.append(char)
    return "".join(kept)


def clean_stderr(text):
    """Make swipl's messages readable for students."""
    text = _THREAD_TAG.sub(r"\1: ", text)
    text = _HALT_STATUS_LINE.sub("", text)  # we explain exit 1 ourselves
    return text.replace(CONTAINER_SOURCE_PATH, "main.pl")


def _with_note(text, note):
    text = text if not text or text.endswith("\n") else text + "\n"
    return text + note + "\n"


def _streams(result):
    out = clip_text(result.stdout)
    err = clean_stderr(result.stderr.decode("utf-8", errors="replace"))
    if result.stdout_truncated:
        err = _with_note(err, TRUNCATED_NOTE)
    return out, err


def _final(err):
    return clip_text(err)


# ---------------------------------------------------------------- mapping

def map_result(result):
    """RunResult -> API_SPEC response. Order matters; see README."""
    if result.infra_error:
        return internal_error(result.infra_error)

    raw_err = result.stderr.decode("utf-8", errors="replace")
    code = result.exit_code
    out, err = _streams(result)

    # 1. Docker could not start the container or the command in it.
    if not result.timed_out and code in (125, 126, 127):
        hint = ""
        if "No such image" in raw_err or "Unable to find image" in raw_err:
            hint = f"\nBuild the image with: {IMAGE_BUILD_COMMAND}"
        return internal_error(_final("Docker failed to run SWI-Prolog: " + raw_err.strip() + hint))

    # 2. Syntax error while loading -> compile_error, whatever happened after.
    if _LOAD_SYNTAX_ERROR.search(raw_err):
        # main/0 is often "missing" only because its clause did not parse,
        # so the syntax error is the message that matters.
        return response("compile_error", stderr=_final(_NO_MAIN_LINE.sub("", err)))

    # 3. Nothing to run.
    if code == NO_MAIN_EXIT_CODE and NO_MAIN_MARKER in raw_err:
        return response("compile_error", stderr=_final(err))

    # 4. Time limit: in-container `timeout` (124) or the host backstop.
    if result.timed_out or code == 124:
        return response("timeout", out, _final(err), None, RUN_LIMIT_S * 1000)

    # 5. Killed (137). Memory if it died early, otherwise it hit the time
    #    limit and ignored SIGTERM.
    if code == 137:
        if result.elapsed_ms >= RUN_LIMIT_S * 1000:
            return response("timeout", out, _final(err), None, RUN_LIMIT_S * 1000)
        return response("runtime_error", out, _final(_with_note(err, MEMORY_NOTE)), 137, result.elapsed_ms)

    # 6. ":- initialization(main)." whose goal failed: swipl only warns and
    #    exits 0.
    if code == 0 and _INIT_GOAL_FAILED.search(raw_err):
        return response("runtime_error", out, _final(_with_note(err, INIT_FAILED_NOTE)), 1, result.elapsed_ms)

    if code == 0:
        return response("success", out, _final(err), 0, result.elapsed_ms)

    # 7. Exit 1: main failed, an error was printed (--on-error=status), or
    #    halt(1). Add a note only when swipl said nothing.
    if code == 1 and not err.strip():
        err = GOAL_FAILED_NOTE + "\n"

    return response("runtime_error", out, _final(err), code, result.elapsed_ms)
