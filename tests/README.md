# Integration Testing and Quality Assurance

**Owner:** Group 7

## All-language smoke test

`smoke_all_languages.py` sends three requests to every `languages/<language>/execute` module:

1. An echo program with stdin, which must give `success` with the right `stdout`.
2. A syntax error, which must give `compile_error` with diagnostics and `exit_code: null`.
3. A program that fails at runtime, which must give `runtime_error` with a non-zero `exit_code`.

It needs Docker and the images listed in [languages/README.md](../languages/README.md#install).

```bash
python3 tests/smoke_all_languages.py              # every language
python3 tests/smoke_all_languages.py ruby php     # selected languages
```

The C++ module's unit tests cover the shared runner itself (Docker flags, timeouts, signal deaths, malformed requests): `cd languages/cpp && python3 -m unittest tests.test_cpp_module`.
