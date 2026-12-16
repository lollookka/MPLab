"""Read source inside the container. The host never compiles or executes it."""
import os
import sys
import traceback
from pathlib import Path

SOURCE_PATH = "/work/main.py"
SOURCE_LIMIT = 2 * 1024 * 1024


def read_exact(length):
    buffer = bytearray()
    while len(buffer) < length:
        chunk = os.read(0, length - len(buffer))
        if not chunk:
            raise EOFError("Incomplete source frame")
        buffer.extend(chunk)
    return bytes(buffer)


def main():
    stage = sys.argv[1]
    if stage == "compile":
        source = sys.stdin.buffer.read(SOURCE_LIMIT + 1)
        if len(source) > SOURCE_LIMIT:
            raise ValueError("Source exceeds the module limit")
        os.write(1, b"R")
        try:
            compile(source, SOURCE_PATH, "exec")
        except (SyntaxError, ValueError) as error:
            traceback.print_exception(error, limit=0)
            return 1
        return 0

    if stage != "run":
        raise ValueError("Unexpected sandbox stage")
    length = int.from_bytes(read_exact(4), "big")
    if length > SOURCE_LIMIT:
        raise ValueError("Source exceeds the module limit")
    Path(SOURCE_PATH).write_bytes(read_exact(length))
    os.write(1, b"R")
    os.execv(sys.executable, [sys.executable, "-I", "-S", "-B", "-u", "-X", "utf8", SOURCE_PATH])


if __name__ == "__main__":
    sys.exit(main())
