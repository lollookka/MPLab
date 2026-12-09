# Language modules: shared sandbox runner

Every module's `execute` is the same three-line launcher:

```sh
#!/bin/sh
exec python3 "$(dirname "$0")/../cpp/executor.py" <language>
```

[`cpp/executor.py`](cpp/executor.py) reads one request `{language, source_code, stdin}` on stdin and writes one response `{status, stdout, stderr, exit_code, execution_time_ms}` on stdout ([API_SPEC.md](../API_SPEC.md) §1–§3). Then it exits 0. Its `LANGS` table holds one row per language, and every image is an official Docker Hub image with no custom builds.

| Language | Image | Check (10 s, failure is `compile_error`) | Run (5 s) |
|---|---|---|---|
| c | `gcc:13` | `gcc main.c -o prog -lm` | `./prog` |
| cpp | `gcc:13` | `g++ main.cpp -o prog` | `./prog` |
| java | `eclipse-temurin:21-jdk` | `javac -d . <Class>.java` | `java -cp . <Class>` |
| python | `python:3.13-slim` | `python -m py_compile main.py` | `python -I main.py` |
| javascript | `node:22-alpine` | `node --check main.js` | `node main.js` |
| go | `golang:1.23-alpine` | `go build -o prog main.go` | `./prog` |
| ruby | `ruby:3.4-slim` | `ruby -c main.rb` | `ruby main.rb` |
| php | `php:8.3-cli-alpine` | `php -l main.php` | `php main.php` |
| haskell | `haskell:9.6.7-slim-bullseye` | `ghc -O0 -o prog main.hs` | `./prog` |
| prolog | `swipl:stable` | each clause is read with `read_term/3` | `swipl -q -g main -t halt main.pl` |

Language rules:
- **Java:** the file is named after the first `public class` (default `Main`).
- **Prolog:** the program must define `main/0`.
- **Go:** compiles share one build cache on the host (`$TMPDIR/mplab-go-cache-<uid>`), so only the first build after a reboot rebuilds the standard library (about 9 s). Only the Go toolchain writes to this cache, because `go build` never runs user code.

## Sandbox

Each request gets one temp folder and two throwaway containers: a check container that can write to `/code`, and a run container where `/code` is read-only. Both use:
- `--network none`
- `--memory=256m --memory-swap=256m --cpus=1 --pids-limit=64`
- `--read-only --tmpfs /tmp`
- `--cap-drop=ALL --security-opt=no-new-privileges`
- the host user's uid:gid
- `--pull=never`

How results are reported:
- **Missing image:** `internal_error`, never `compile_error`.
- **Signal deaths:** `exit_code = 128 + signal` (segfault 139, abort 134, out of memory 137), with `killed by signal SIGxxx` appended to `stderr`.
- **Timeout:** `exit_code` is `null` and `execution_time_ms` is 5000.
- **Output:** cut at 64 KB.

## Install

```bash
docker pull gcc:13 eclipse-temurin:21-jdk python:3.13-slim node:22-alpine golang:1.23-alpine \
  ruby:3.4-slim php:8.3-cli-alpine haskell:9.6.7-slim-bullseye swipl:stable
python3 tests/smoke_all_languages.py              # all languages: echo, syntax error, crash
python3 tests/smoke_all_languages.py ruby go      # just some of them
printf '%s' '{"language":"ruby","source_code":"puts 10 + 20","stdin":""}' | languages/ruby/execute
```

`docker pull` takes one image at a time on older Docker versions. Loop over the names if yours does.
