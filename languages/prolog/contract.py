"""Shared constants and the hand-off between the runner (part 1) and the
result mapping (part 2).

The runner fills in a RunResult. The mapping turns a RunResult into the
API_SPEC Section 2 response. Neither side reaches into the other's code.
Agree on this file first, then work on your side in parallel.
"""

from dataclasses import dataclass
from typing import Optional

LANGUAGE = "prolog"

# API_SPEC Section 4 limits
RUN_LIMIT_S = 5
MEMORY_LIMIT = "256m"
OUTPUT_LIMIT_BYTES = 64 * 1024

# Our own limits
SOURCE_LIMIT_BYTES = 64 * 1024
REQUEST_LIMIT_BYTES = 1024 * 1024
HOST_GRACE_S = 3  # extra seconds before the host kills a stuck container

# Docker image built by part 3 (see docker/Dockerfile)
DEFAULT_IMAGE = "mplab-prolog:10.1.21"
IMAGE_BUILD_COMMAND = "docker build -t mplab-prolog:10.1.21 languages/prolog/docker"

# Where the submitted file sits inside the container. swipl uses this path
# in its messages, so the mapping looks for it.
CONTAINER_SOURCE_PATH = "/code/main.pl"

# The runner's entry check exits with this code and prints this marker when
# the program has no main/0 and no initialization(main) directive.
NO_MAIN_EXIT_CODE = 65
NO_MAIN_MARKER = "MPLab: no main/0 predicate found"


@dataclass(frozen=True)
class RunResult:
    """What one run of swipl produced.

    exit_code    exit code of `docker run`, which passes on the inner exit
                 code (124 from timeout, 137 when killed, 125 to 127 when
                 Docker itself failed). None when the host had to kill the
                 run or it never started.
    stdout       raw bytes, at most OUTPUT_LIMIT_BYTES
    stderr       raw bytes, at most OUTPUT_LIMIT_BYTES
    elapsed_ms   wall time of the run, measured on the host
    timed_out    True when the host backstop killed the run
    stdout_truncated / stderr_truncated
                 True when the program wrote more than the limit
    infra_error  set when the run could not happen at all (Docker missing,
                 temp dir failed). The mapping turns it into internal_error.
    """

    exit_code: Optional[int]
    stdout: bytes = b""
    stderr: bytes = b""
    elapsed_ms: int = 0
    timed_out: bool = False
    stdout_truncated: bool = False
    stderr_truncated: bool = False
    infra_error: Optional[str] = None
