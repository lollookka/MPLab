# JavaScript Module

**Owner:** Group 5

**Compiler / interpreter:** Node.js

This module receives a request in the format described in [API_SPEC.md](../../API_SPEC.md) (Section 1) and returns a response in the Section 2 format.

## How it runs

`execute` runs the shared Docker sandbox runner, the same one every MPLab language uses. See [languages/README.md](../README.md) for the sandbox, limits, status mapping and install steps.

- Image: `node:22-alpine` (official, no custom build)
- Check (10 s, failure is `compile_error`): `node --check main.js`
- Run (5 s): `node main.js`

```bash
docker pull node:22-alpine
python3 tests/smoke_all_languages.py javascript
```

Still to add by the owning group: the language write-up and five or more example programs.
