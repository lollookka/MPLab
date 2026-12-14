# Haskell Module: Integration and Testing (Task E)

**Owner:** Group 9, Member 4 (Integration & Testing)
**Module under test:** [`languages/haskell/execute`](../execute) → [`executor.py`](../executor.py) (Member 2, Task C)
**Specification:** [API_SPEC.md](../../../API_SPEC.md) v1.1, Sections 1 to 4 and 7

## How to run

From the repository root:

```bash
# everything, and regenerate the evidence/ folder
python3 languages/haskell/tests/run_task_e.py

# or one suite at a time
python3 -m unittest discover -s languages/haskell/tests -v
python3 -m unittest languages/haskell/tests/test_unit_executor.py -v
```

Requirements: Python 3 (standard library only). The unit tests need nothing else. The module, API and cross-group tests need the Docker sandbox image (`docker pull haskell:9.6.7-slim-bullseye`) or a local `ghc` with `MPLAB_HASKELL_SANDBOX=local`; the API tests also need the controller (`cd controller && cargo build --release --locked`). Tests that cannot run on a machine are skipped, not failed.

## Test levels

| File | Level | IDs | What it covers |
|---|---|---|---|
| `test_haskell_module.py` | Module (Member 2) | – | Member 2's own smoke tests, kept unchanged |
| `test_unit_executor.py` | Unit | U01–U24 | Request validation, status classification, limits, cleanup, sandbox flags, JSON envelope. GHC and Docker are mocked |
| `test_integration_module.py` | Module integration | M01–M30 | Real Haskell programs through the `execute` launcher, exactly as the controller calls it |
| `test_api_integration.py` | End-to-end and cross-group | A01–A10, D01–D06, X01–X03 | Group 2's controller over HTTP, Member 3's Task D examples, other groups' modules |
| `run_task_e.py` | Evidence | – | Runs all of the above and writes `evidence/` |

## Test cases required by the brief (Task E)

| Category | Test cases |
|---|---|
| Successful execution | M01 hello world, M02–M03 stdin, M04 Unicode, M05 module header + imports, M06 LANGUAGE pragma, M07 laziness, M08 CRLF, M09 warnings, A02–A03, A08, D01–D05 |
| Invalid code | M10 syntax, M11 type, M12 scope, M13 missing `main`, M14 wrong module name, M15 empty source, M16 unknown import, A04, D06, U09–U10 |
| Runtime errors | M17 `error`, M18 `exitWith 3`, M19 divide by zero, M20 `head []`, M21 non-exhaustive patterns, M22 EOF on stdin, M23 output kept before crash, A05, U11–U13 |
| Limits and sandbox | M24 timeout, M25 64 KB output cap, M26 256 MB memory, M27 read-only filesystem, A06, U14, U17, U20–U21, U24 |
| API contract | U01–U07, U22–U23, M28–M29, A01, A07, A09, X03 |
| Concurrency and clean-up | M30, A10, U18–U19 |
| Cross-group integration | X01–X02 (all connected modules through one controller), Group 2's `integration_check.py`, frontend screenshots |

## Latest results

Recorded by `run_task_e.py` on 13 Dec 2026, Docker sandbox, controller run as an unprivileged user as in `controller/DEPLOYMENT.md`. Full logs are in [`evidence/`](evidence/).

| Suite | Run | Passed | Failed | Skipped |
|---|---|---|---|---|
| Member 2 module tests | 9 | 9 | 0 | 0 |
| Unit tests (U01–U24) | 24 | 24 | 0 | 0 |
| Module integration tests (M01–M30) | 30 | 30 | 0 | 0 |
| API, Task D and cross-group tests | 15 | 15 | 0 | 0 |
| **Total** | **78** | **78** | **0** | **0** |

Evidence files:

- [`evidence/unittest-results.txt`](evidence/unittest-results.txt): verbose output of every test
- [`evidence/api-samples.md`](evidence/api-samples.md): real request/response pairs for success, stdin, compile error, runtime error and timeout
- [`evidence/cross-group-matrix.md`](evidence/cross-group-matrix.md): the same three checks against every connected language
- [`evidence/group2-integration-check.txt`](evidence/group2-integration-check.txt): Group 2's own checker run for Haskell
- [`evidence/screenshots/`](evidence/screenshots/): the shared frontend (Group 3) running Haskell: success, compile error, runtime error, timeout
- [`evidence/environment.txt`](evidence/environment.txt): versions, image digest and commit tested

## Findings

| # | Finding | Owner | Status |
|---|---|---|---|
| F1 | Group 2's `controller/tests/integration_check.py` Haskell **timeout** snippet does not compile (`let go n = n \`seq\` go (n + 1 :: Int) in print (go 0)`: ambiguous type of `go 0`), so that check reports `compile_error` instead of `timeout`. Our module is correct (M24, A06 pass). Suggested fix: `main = let { go :: Int -> Int; go n = n \`seq\` go (n + 1) } in print (go 0)` | Group 2 | To report to Group 2 |
| F2 | `languages/haskell/README.md` says to build `mplab-haskell-toolchain:9.6.7`, but `executor.py` runs `haskell:9.6.7-slim-bullseye`. Deployment must pull the second image or change `DOCKER_IMAGE` | Member 1 / 2 | To fix in README |
| F3 | A program killed by the 256 MB memory limit returns `runtime_error`, exit 137, with an **empty** `stderr`; students see no reason. Suggest adding "killed: memory limit (256 MB) exceeded" when the code is 137 | Member 2 | Suggestion |
| F4 | In Docker mode `execution_time_ms` includes about 200 ms of container start-up, so even `main = pure ()` reports about 214 ms | Member 2 | Documented limitation |
| F5 | The sandbox runs as the controller's UID. This is safe when the controller runs as the unprivileged `mplab` user (DEPLOYMENT.md); if it were started as root, submissions would run as root inside the container (still without capabilities or network) | Deployment | Documented; U21 checks the mapping |
| F6 | Cross-group: on a host where `gcc:13` had not been pulled yet, a C request hit the 10 s compile limit during the image pull and left a `mplab-c-compile-*` container in the *Created* state (API_SPEC §7.6 asks for no leftovers). Pre-pull images on the VM | Group 1 | To report to Group 1 |
| F7 | Local mode (`MPLAB_HASKELL_SANDBOX=local`) enforces time and output limits only. M26 and M27 skip in that mode. Deployment must use Docker | Member 2 | By design |
