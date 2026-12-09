# Prolog Module

**Owner:** Group 10

**Compiler / interpreter:** SWI-Prolog

This module receives a request in the format described in [API_SPEC.md](../../API_SPEC.md) (Section 1) and returns a response in the Section 2 format.

## How it runs

`execute` runs the shared Docker sandbox runner, the same one every MPLab language uses. See [languages/README.md](../README.md) for the sandbox, limits, status mapping and install steps.

- Image: `swipl:stable` (official, no custom build)
- Check (10 s, failure is `compile_error`): `each clause is read with read_term/3`
- Run (5 s): `swipl -q -g main -t halt main.pl`

**Programs must define `main/0`**: it is the goal that runs. If it fails or throws, the status is `runtime_error`.

```bash
docker pull swipl:stable
python3 tests/smoke_all_languages.py prolog
```

Still to add by the owning group: the language write-up and five or more example programs.
