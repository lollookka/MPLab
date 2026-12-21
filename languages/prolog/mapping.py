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
STDOUT_CUT_NOTE = "[MPLab: stdout cut off at 64 KB]"
STDERR_CUT_NOTE = "[MPLab: stderr cut off at 64 KB]"
GOAL_FAILED_NOTE = "Goal failed: main/0 has no solution (or the program called halt(1))."
INIT_FAILED_NOTE = "Goal failed: the initialization(main) goal has no solution."
MEMORY_NOTE = ("MPLab: the program was killed (exit 137), most likely for going over "
               "the 256 MB memory limit.")

# A syntax error while loading the file. swipl keeps loading after it and
# can still run main, so the exit code alone is not enough. The path anchor
# keeps a syntax error from read/1 on stdin (a runtime problem) out of this.
_LOAD_SYNTAX_ERROR = re.compile(re.escape(CONTAINER_SOURCE_PATH) + r":\d+:\d+: Syntax error")
_INIT_GOAL_FAILED = re.compile(re.escape(CONTAINER_SOURCE_PATH) + r":\d+: Initialization goal failed")
_THREAD_TAG = re.compile(r"^(ERROR|Warning): \[Thread main\] ", re.MULTILINE)
_HALT_STATUS_LINE = re.compile(r"^Warning: Halting with status \d+ due to .*\n?", re.MULTILINE)
_NO_MAIN_LINE = re.compile(r"^" + re.escape(NO_MAIN_MARKER) + r".*\n?", re.MULTILINE)

# Exit codes 124 to 127 and 137 mean something to `timeout` and Docker, but a
# program can also end with halt(124) and so on, and that code is passed on
# unchanged. So the code alone is never enough. We also look for the message
# that only `timeout` or Docker prints in that case.
#
# `timeout --verbose` prints this line when the time limit is hit.
_TIMEOUT_SIGNAL = re.compile(r"^timeout: sending signal \w+ to command .*\n?", re.MULTILINE)
# Docker could not start the container ("docker: Error response from daemon:
# ..."), or `timeout` could not start swipl ("timeout: failed to run command
# ..."). Either way swipl never ran, so this is the first thing on stderr.
_SANDBOX_FAILED = re.compile(r"\A(docker: |timeout: (?!sending signal))")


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
    return _clip_to(text, OUTPUT_LIMIT_BYTES)


def _clip_to(text, limit):
    """Keep at most `limit` bytes of text, whole characters only."""
    kept, size = [], 0
    for char in text:
        size += len(char.encode("utf-8"))
        if size > limit:
            break
        kept.append(char)
    return "".join(kept)


def clean_stderr(text):
    """Make swipl's messages readable for students."""
    text = _THREAD_TAG.sub(r"\1: ", text)
    text = _HALT_STATUS_LINE.sub("", text)  # we explain exit 1 ourselves
    text = _TIMEOUT_SIGNAL.sub("", text)  # the timeout status says it already
    return text.replace(CONTAINER_SOURCE_PATH, "main.pl")


def _decode_stderr(result):
    # When stderr was cut, its last character may be cut in half. Leave
    # that half out instead of showing a replacement mark.
    decoder = codecs.getincrementaldecoder("utf-8")("replace")
    return decoder.decode(result.stderr, final=not result.stderr_truncated)


def _cut_notes(result):
    """Notes for each stream that went over the limit, in stream order."""
    notes = []
    if result.stdout_truncated:
        notes.append(STDOUT_CUT_NOTE)
    if result.stderr_truncated:
        notes.append(STDERR_CUT_NOTE)
    return notes


def _final(err, notes=()):
    """Clip stderr to OUTPUT_LIMIT_BYTES and add the notes at the end.

    Room for the notes is kept first, so a note is never cut off even when
    stderr itself is full.
    """
    tail = "".join(note + "\n" for note in notes)
    if tail and err and not err.endswith("\n"):
        tail = "\n" + tail
    room = OUTPUT_LIMIT_BYTES - len(tail.encode("utf-8"))
    return _clip_to(err, room) + tail


def _timed_out(result, raw_err):
    """True when the time limit ended the run, not the program itself."""
    if result.timed_out:  # the host backstop
        return True
    if result.exit_code not in (124, 137):
        return False
    if _TIMEOUT_SIGNAL.search(raw_err):
        return True
    # A program that filled stderr loses the timeout line, because stderr
    # stops being kept at 64 KB. `timeout` only fires at the limit, so a
    # run that ended before it was the program's own exit.
    return result.stderr_truncated and result.elapsed_ms >= RUN_LIMIT_S * 1000


# ---------------------------------------------------------------- mapping

def map_result(result):
    """RunResult -> API_SPEC response. Order matters; see README."""
    if result.infra_error:
        return internal_error(result.infra_error)

    raw_err = _decode_stderr(result)
    code = result.exit_code
    out = clip_text(result.stdout)
    err = clean_stderr(raw_err)
    cut = _cut_notes(result)

    # 1. Docker could not start the container, or `timeout` could not start
    #    swipl. Exit 125, 126 or 127 from a program (halt(125)) is not this:
    #    it falls through and becomes a runtime_error with that code.
    if (not result.timed_out and code in (125, 126, 127)
            and not result.stdout and _SANDBOX_FAILED.match(raw_err)):
        hint = ""
        if "No such image" in raw_err or "Unable to find image" in raw_err:
            hint = f"\nBuild the image with: {IMAGE_BUILD_COMMAND}"
        return internal_error(_final("Docker failed to run SWI-Prolog: " + raw_err.strip() + hint))

    # 2. Syntax error while loading -> compile_error, whatever happened after.
    if _LOAD_SYNTAX_ERROR.search(raw_err):
        # main/0 is often "missing" only because its clause did not parse,
        # so the syntax error is the message that matters. stdout is
        # dropped, so only a stderr cut note applies.
        notes = [STDERR_CUT_NOTE] if result.stderr_truncated else []
        return response("compile_error", stderr=_final(_NO_MAIN_LINE.sub("", err), notes))

    # 3. Nothing to run.
    if code == NO_MAIN_EXIT_CODE and NO_MAIN_MARKER in raw_err:
        return response("compile_error", stderr=_final(err, cut))

    # 4. Time limit: `timeout` fired in the container (exit 124, or 137 when
    #    the program ignored SIGTERM), or the host backstop killed the run.
    #    A program's own halt(124) is not a timeout; see _timed_out.
    if _timed_out(result, raw_err):
        return response("timeout", out, _final(err, cut), None, RUN_LIMIT_S * 1000)

    # 5. Killed (137) with no timeout line. Memory if it died early,
    #    otherwise it hit the time limit and ignored SIGTERM.
    if code == 137:
        if result.elapsed_ms >= RUN_LIMIT_S * 1000:
            return response("timeout", out, _final(err, cut), None, RUN_LIMIT_S * 1000)
        return response("runtime_error", out, _final(err, cut + [MEMORY_NOTE]), 137, result.elapsed_ms)

    # 6. ":- initialization(main)." whose goal failed: swipl only warns and
    #    exits 0.
    if code == 0 and _INIT_GOAL_FAILED.search(raw_err):
        return response("runtime_error", out, _final(err, cut + [INIT_FAILED_NOTE]), 1, result.elapsed_ms)

    if code == 0:
        return response("success", out, _final(err, cut), 0, result.elapsed_ms)

    # 7. Exit 1: main failed, an error was printed (--on-error=status), or
    #    halt(1). Add a note only when swipl said nothing.
    if code == 1 and not err.strip():
        err = GOAL_FAILED_NOTE + "\n"

    # Any other code, including a program's own halt(124) to halt(127).
    return response("runtime_error", out, _final(err, cut), code, result.elapsed_ms)
