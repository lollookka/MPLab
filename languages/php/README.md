# MPLab PHP Runner

**Owner:** Group 8 Crashouts

## How it runs

`execute` runs the shared Docker sandbox runner, the same one every MPLab language uses. See [languages/README.md](../README.md) for the sandbox, limits, status mapping and install steps.

- Image: `php:8.3-cli-alpine` (official, no custom build)
- Check (10 s, failure is `compile_error`): `php -l main.php`
- Run (5 s): `php main.php`

```bash
docker pull php:8.3-cli-alpine
python3 tests/smoke_all_languages.py php
```
