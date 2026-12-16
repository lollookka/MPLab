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
   timeout --kill-after=1 5 swipl --on-error=status -f none -q -g <entry check> -g main -t halt /code/main.pl
   ```

   The container has no network, 256 MB memory with no swap, 1 CPU, 64 processes, a read-only file system, no Linux capabilities and a non-root user. If the container is still running 3 seconds after the limit, the host removes it. The temp dir is always deleted.
4. `mapping.map_result` turns the exit code and stderr into the API status (table below), clips output to 64 KB and tidies swipl's messages.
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

| swipl result | status | exit_code | notes |
|---|---|---|---|
| Docker exit 125, 126 or 127 | `internal_error` | null | Docker could not start. Says how to build the image if it is missing |
| Syntax error while loading `main.pl` (any exit code) | `compile_error` | null | swipl keeps loading after a syntax error and may still run `main`, so we look for `main.pl:LINE:COL: Syntax error` in stderr, not just the exit code. stdout is dropped |
| No `main/0` and no `initialization(main)` | `compile_error` | null | The entry check prints a clear message and exits 65 |
| exit 124, or killed by the host backstop | `timeout` | null | `execution_time_ms` = 5000. Partial output is kept |
| exit 137 before 5 s | `runtime_error` | 137 | Memory limit. A note is added to stderr |
| exit 137 after 5 s | `timeout` | null | Ignored SIGTERM and was killed |
| exit 0, but `Initialization goal failed` | `runtime_error` | 1 | swipl only warns about this |
| exit 0 | `success` | 0 | Warnings (for example singleton variables) stay in stderr and are not errors |
| exit 1 | `runtime_error` | 1 | `main` failed, an error was printed while loading (`--on-error=status`), or `halt(1)`. If swipl printed nothing, we add "Goal failed: main/0 has no solution" |
| exit 2 | `runtime_error` | 2 | Uncaught exception, for example an unknown procedure or division by zero |
| any other exit code | `runtime_error` | that code | For example `halt(7)` |

A syntax error from `read/1` on stdin is a runtime problem and stays `runtime_error`.

Output over 64 KB is cut at a character boundary and `[MPLab: output cut off at 64 KB]` is added to stderr. In stderr, `[Thread main]` tags and the `Halting with status` line are removed and `/code/main.pl` is shown as `main.pl`.

`execution_time_ms` is measured on the host around `docker run`, so it includes about 0.2 s of container start-up.

## Host requirements

- Linux host (or Docker Desktop) with Docker Engine 20.10 or newer, and the user running the controller allowed to use Docker
- Python 3.8 or newer (standard library only)
- The sandbox image, built once from the repository root:

  ```sh
  docker build -t mplab-prolog:10.1.21 languages/prolog/docker
  sh languages/prolog/docker/verify.sh
  ```

  The image is `swipl:10.1.21`, pinned by digest. Set `MPLAB_PROLOG_IMAGE` to use a different tag.

No SWI-Prolog install is needed on the host.

## Check the module

```sh
printf '%s' '{"language":"prolog","source_code":"main :- write(hi), nl.","stdin":""}' | languages/prolog/execute
python3 -m unittest discover -s languages/prolog/tests -v
```

The tests that run real Prolog are skipped when Docker or the image is missing.
