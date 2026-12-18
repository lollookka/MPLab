# Prolog Module

**Owner:** Group 10 (Team Denuvo)

**Compiler / interpreter:** SWI-Prolog 10.1.21, run in Docker

This module receives a request in the format described in [API_SPEC.md](../../API_SPEC.md) (Section 1) and returns a response in the Section 2 format, following the module contract in Section 7.

- [Task A language investigation](docs/investigation.md)
- [Task B installation and configuration](docs/installation.md)
- [Task D examples](examples/README.md)
- [Tests](tests/)

## How it works

1. `execute` starts `executor.py`, which reads one JSON request from stdin.
2. `mapping.parse_request` checks it. Bad JSON or wrong field types give `internal_error`. A `language` other than `prolog` gives `unsupported_language`. Source over 64 KB gives `compile_error`.
3. `runner.run_prolog` writes the program to a new temp dir (`mplab-prolog-*`), mounts it read-only into a container named `mplab-prolog-<random>`, and runs:

   ```
   timeout --verbose --kill-after=1 5 swipl --on-error=status -f none -q -g <entry check> -g main -t halt /code/main.pl
   ```

   The two `-g` goals are left out when the program starts itself with `:- initialization(main).` (see below). `--verbose` makes `timeout` print a line to stderr when the time limit is hit, which is how a real timeout is told apart from a program that calls `halt(124)`.

   The container has no network, 256 MB memory with no swap, 1 CPU, 64 processes, a read-only file system, no Linux capabilities and a non-root user. If the container is still running 3 seconds after the limit, the host removes it. The temp dir is always deleted.
4. `mapping.map_result` turns the exit code and stderr into the API status (table below), clips stdout and stderr to 64 KB each and tidies swipl's messages.
5. `executor.py` prints one JSON object and exits 0.

### Writing a program

Either style works:

```prolog
main :- write('Hello'), nl.
```

```prolog
:- initialization(main).
main :- write('Hello'), nl, halt.
```

When the source has an `:- initialization(main).` (or `initialization(main, main)`) directive, the module does not add `-g main`, so `main` never runs twice. This is the style of the frontend template and of the controller's integration check.

`read/1` reads Prolog terms, so input must end with a full stop, for example `7.`. Use `read_string(user_input, _, S)` to read raw text.

## Result mapping

Rules are checked top to bottom. A program can end with any exit code, including the ones `timeout` and Docker use (124 to 127, 137), so those codes only count as a timeout or a sandbox failure when the message that `timeout` or Docker prints is there too.

| swipl result | status | exit_code | notes |
|---|---|---|---|
| Exit 125, 126 or 127, no stdout, and stderr starts with `docker: ` or `timeout: failed to run command` | `internal_error` | null | Docker could not start the container, or swipl could not be started in it. Says how to build the image if it is missing |
| Syntax error while loading `main.pl` (any exit code) | `compile_error` | null | swipl keeps loading after a syntax error and may still run `main`, so we look for `main.pl:LINE:COL: Syntax error` in stderr, not just the exit code. stdout is dropped |
| No `main/0` and no `initialization(main)` | `compile_error` | null | The entry check prints a clear message and exits 65 |
| exit 124 or 137 with the `timeout: sending signal` line, or killed by the host backstop | `timeout` | null | `execution_time_ms` = 5000. Partial output is kept and the `timeout:` line is removed. If stderr went over 64 KB the line is lost, so then exit 124 or 137 at or after 5 s counts as a timeout |
| exit 137 before 5 s, no timeout line | `runtime_error` | 137 | Usually the memory limit. A note is added to stderr. A program's own `halt(137)` ends up here too |
| exit 137 after 5 s, no timeout line | `timeout` | null | Ignored SIGTERM and was killed |
| exit 0, but `Initialization goal failed` | `runtime_error` | 1 | swipl only warns about this |
| exit 0 | `success` | 0 | Warnings (for example singleton variables) stay in stderr and are not errors |
| exit 1 | `runtime_error` | 1 | `main` failed, an error was printed while loading (`--on-error=status`), or `halt(1)`. If swipl printed nothing, we add "Goal failed: main/0 has no solution" |
| exit 2 | `runtime_error` | 2 | Uncaught exception, for example an unknown procedure or division by zero |
| any other exit code | `runtime_error` | that code | For example `halt(7)`, and a program's own `halt(124)`, `halt(125)`, `halt(126)` or `halt(127)` |

A syntax error from `read/1` on stdin is a runtime problem and stays `runtime_error`.

### Output limits

stdout and stderr are each kept up to 64 KB and cut at a character boundary. For each stream that was cut, a note is added at the end of stderr: `[MPLab: stdout cut off at 64 KB]` and `[MPLab: stderr cut off at 64 KB]`. Room for the notes is kept, so they are never cut off themselves and stderr stays within 64 KB. In a `compile_error`, stdout is dropped, so only the stderr note can appear.

In stderr, `[Thread main]` tags, the `Halting with status` line and the `timeout: sending signal` line are removed, and `/code/main.pl` is shown as `main.pl`.

`execution_time_ms` is measured on the host around `docker run`, so it includes about 0.2 s of container start-up.

## Host requirements

- Linux host (or Docker Desktop) with Docker Engine 20.10 or newer, and the user running the controller allowed to use Docker
- Python 3.8 or newer (standard library only)
- The sandbox image, built once from the repository root:

  ```sh
  docker build -t mplab-prolog:10.1.21 languages/prolog/docker
  sh languages/prolog/docker/verify.sh
  ```

  The image is based on `swipl:10.1.21`, pinned by digest in [docker/Dockerfile](docker/Dockerfile). Set `MPLAB_PROLOG_IMAGE` to use a different tag. No SWI-Prolog install is needed on the host.

## Check the module

```sh
printf '%s' '{"language":"prolog","source_code":"main :- write(hi), nl.","stdin":""}' | languages/prolog/execute
```

How to run the tests and what they cover: [tests/README.md](tests/README.md).
