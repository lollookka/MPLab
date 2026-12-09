# MPLab Java Module (Group 3)

Compiles and runs Java programs for MPLab following [`API_SPEC.md`](../../API_SPEC.md) (v1.1).

## How it runs

`execute` runs the shared Docker sandbox runner, the same one every MPLab language uses. See [languages/README.md](../README.md) for the sandbox, limits, status mapping and install steps.

- Image: `eclipse-temurin:21-jdk` (official, no custom build)
- Check (10 s, failure is `compile_error`): `javac -d . <Class>.java`
- Run (5 s): `java -cp . <Class>`

The file is named after the first `public class` (default `Main`).

```bash
docker pull eclipse-temurin:21-jdk
python3 tests/smoke_all_languages.py java
```
