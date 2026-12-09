# Prolog Module

**Owner:** Group 10

**Compiler / interpreter:** SWI-Prolog

This module receives a request in the format described in [API_SPEC.md](../../API_SPEC.md) (Section 1) and returns a response in the Section 2 format.

## How it runs

`execute` hands the request to the shared Docker sandbox runner in [`../cpp/executor.py`](../cpp/executor.py) (its `LANGS` table), which writes the source to a temp folder and runs two throwaway `swipl:9` containers with no network, 256 MB memory, 1 CPU, 64 processes, a read-only filesystem and no capabilities:

1. **Check** (10 s): `every clause is read with read_term/3 (syntax check only)`. A failure is `compile_error` with the diagnostics in `stderr`.
2. **Run** (5 s, source mounted read-only): `swipl -q -g main -t halt main.pl`. Output is cut at 64 KB; a signal death reports `128 + signal` (segfault 139, out of memory 137).

**Programs must define `main/0`**: it is the goal that runs. If `main` fails or throws, the status is `runtime_error`.

## Install

```bash
docker pull swipl:9
printf '%s' '{"language":"prolog","source_code":"...","stdin":""}' | languages/prolog/execute
python3 tests/smoke_all_languages.py prolog
```

Still to add by the owning group: the language write-up and five or more example programs.
