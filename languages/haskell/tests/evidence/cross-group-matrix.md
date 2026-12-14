# Cross-group matrix through the shared controller

Each connected module gets a valid program, invalid code and a program that exits 7.
`internal_error` usually means that module's toolchain or Docker image is missing on this host.

| Language | Connected | Valid program | Invalid code | Exit 7 |
|---|---|---|---|---|
| C | yes | PASS `success` | PASS `compile_error` | PASS `runtime_error` |
| C++ | yes | PASS `success` | PASS `compile_error` | PASS `runtime_error` |
| Java | yes | PASS `success` | PASS `compile_error` | PASS `runtime_error` |
| Python | yes | FAIL `internal_error` | FAIL `internal_error` | FAIL `internal_error` |
| JavaScript | no | - | - | - |
| Go | yes | PASS `success` | PASS `compile_error` | PASS `runtime_error` |
| Ruby | no | - | - | - |
| PHP | yes | FAIL `internal_error` | FAIL `internal_error` | FAIL `internal_error` |
| Haskell | yes | PASS `success` | PASS `compile_error` | PASS `runtime_error` |
| Prolog | no | - | - | - |
