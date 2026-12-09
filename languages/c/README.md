# C Module

**Owner:** Group 1

**Compiler / interpreter:** GCC

This module receives a request in the format described in [API_SPEC.md](../../API_SPEC.md) (Section 1) and returns a response in the Section 2 format.

## How it runs

`execute` runs the shared Docker sandbox runner, the same one every MPLab language uses. See [languages/README.md](../README.md) for the sandbox, limits, status mapping and install steps.

- Image: `gcc:13` (official, no custom build)
- Check (10 s, failure is `compile_error`): `gcc main.c -o prog -lm`
- Run (5 s): `./prog`

```bash
docker pull gcc:13
python3 tests/smoke_all_languages.py c
```

Still to add by the owning group: the language write-up and five or more example programs.
