# Go Module

**Owner:** Group 6

**Compiler / interpreter:** Go toolchain

This module receives a request in the format described in [API_SPEC.md](../../API_SPEC.md) (Section 1) and returns a response in the Section 2 format.

## How it runs

`execute` runs the shared Docker sandbox runner, the same one every MPLab language uses. See [languages/README.md](../README.md) for the sandbox, limits, status mapping and install steps.

- Image: `golang:1.23-alpine` (official, no custom build)
- Check (10 s, failure is `compile_error`): `go build -o prog main.go`
- Run (5 s): `./prog`

Builds share one host build cache, so only the first build after a reboot is slow (about 9 s).

```bash
docker pull golang:1.23-alpine
python3 tests/smoke_all_languages.py go
```

Still to add by the owning group: the language write-up and five or more example programs.
