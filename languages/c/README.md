# C Module

**Owner:** Group 1

**Compiler / interpreter:** GCC

This module receives a request in the format described in [API_SPEC.md](../../API_SPEC.md) (Section 1) and returns a response in the Section 2 format.

## How it runs

`execute` hands the request to the shared Docker sandbox runner in [`../cpp/executor.py`](../cpp/executor.py) (its `LANGS` table), which writes the source to a temp folder and runs two throwaway `gcc:13` containers with no network, 256 MB memory, 1 CPU, 64 processes, a read-only filesystem and no capabilities:

1. **Check** (10 s): `gcc main.c -o prog -lm`. A failure is `compile_error` with the diagnostics in `stderr`.
2. **Run** (5 s, source mounted read-only): `./prog`. Output is cut at 64 KB; a signal death reports `128 + signal` (segfault 139, out of memory 137).

## Install

```bash
docker pull gcc:13
printf '%s' '{"language":"c","source_code":"...","stdin":""}' | languages/c/execute
python3 tests/smoke_all_languages.py c
```

Still to add by the owning group: the language write-up and five or more example programs.
