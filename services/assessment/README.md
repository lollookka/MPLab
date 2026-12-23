# Automated assessment (Group 5)

Runs lecturer test cases against student code via Group 2's `POST /api/execute` (Phase B+) and returns a score for Group 6.

## Phase A (this folder, initial PR)

- `compare.py` — stdout comparison (LF normalization).
- `validation.py` — `max_mark` must be a **positive integer** (not bool/float/zero); empty `test_cases` is rejected.
- `assessor.py` — `assess_submission(source_code, grading, execute_fn=...)` with per-case results and aggregate score.
- `tests/` — unit tests with **mock** `execute_fn` (no controller or lecturer HTTP).

Invalid grading raises `AssessmentValidationError` (subclass of `ValueError`).

## Run tests

From the repository root:

```bash
PYTHONPATH=. python -m pytest services/assessment/tests/ -q
```

## Grading input shape (agreed with Group 4)

```json
{
  "question_id": 1,
  "language": "javascript",
  "max_mark": 10,
  "test_cases": [
    {
      "id": 10,
      "stdin": "",
      "expected_stdout": "42\n",
      "is_hidden": false,
      "sort_order": 1
    }
  ]
}
```

## Assessment output shape

```json
{
  "question_id": 1,
  "passed": 1,
  "total": 1,
  "max_mark": 10,
  "score": 10.0,
  "results": [
    {
      "test_case_id": 10,
      "passed": true,
      "is_hidden": false,
      "status": "success"
    }
  ]
}
```

Failed hidden cases use a generic message only (`sanitize_results_for_student`).

## Later phases

| Phase | Owner focus |
|-------|-------------|
| B | `execute_client` (G2), `grading_client` (G4 `/api/questions/{id}/grading` or storage dev mode) |
| C | HTTP `POST /api/assess` for G6, `INTERFACE.md` |

## Platform wiring (Phase B)

- `execute_client.py` sends test cases to Group 2's `POST /api/execute`.
- `grading_client.py` fetches complete grading data from Group 4 through HTTP or local storage. `max_mark` is required on gradable questions and is passed through unchanged; Phase A `assess_submission` rejects missing or invalid values.
- `service.py` exposes `assess_question(question_id, source_code)` and keeps assessor Phase A logic independent of HTTP and storage.

G4's final HTTP route and port are pending. `MPLAB_GRADING_MODE=storage` is usable now:
`QuestionStorage()` reads `MPLAB_LECTURER_DB` and requests all test cases with hidden cases included.

## Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `MPLAB_CONTROLLER_URL` | `http://127.0.0.1:8000` | Group 2 controller base URL; trailing `/` is removed |
| `MPLAB_EXECUTE_TIMEOUT_SECONDS` | `65.0` | Execute HTTP timeout; values below `65` are rejected |
| `MPLAB_LECTURER_URL` | `http://127.0.0.1:8002` | G4 grading HTTP base URL; final URL/port is pending |
| `MPLAB_GRADING_MODE` | `http` | `http` for G4 endpoint or `storage` for local `QuestionStorage` |
| `MPLAB_LECTURER_DB` | Lecturer storage default | SQLite file or `:memory:` used by `QuestionStorage` |
| `MPLAB_RUN_INTEGRATION` | unset | Set to `1` to enable the live controller integration test |

## Controller 503 policy

`execute_code()` retries one HTTP 503 once after a 0.5-second default delay.
A second 503 raises `ControllerBusyError` with `status_code=503` and controller `stderr`.
Group 6 may add higher-level retry or queue policy later; this client remains a bounded two-attempt client.

## Running tests

PowerShell:

```powershell
$env:PYTHONPATH="."
python -m pytest services/assessment/tests -q
```

Live integration:

```powershell
$env:MPLAB_RUN_INTEGRATION="1"
python -m pytest services/assessment/tests/test_integration.py -q
Remove-Item Env:MPLAB_RUN_INTEGRATION
```

Bash:

```bash
PYTHONPATH=. python -m pytest services/assessment/tests -q
MPLAB_RUN_INTEGRATION=1 python -m pytest services/assessment/tests/test_integration.py -q
```
## Part C �?Assessment HTTP API

From the repository root, start the assessment server:

```powershell
python -m services.assessment.server
```

Default endpoint: `POST http://127.0.0.1:8001/api/assess`. Set `MPLAB_ASSESSMENT_PORT` to use a different port. The server binds to localhost; deployment needs agreed routing with the integration team.

Request JSON fields: `question_id` (positive integer), `source_code` (string); optional `submission_id` is echoed. Use `?student=true` to hide details for failed hidden test cases.

Try an invalid request without running any other service:

```powershell
$body = @{ source_code = 'print(1)' } | ConvertTo-Json
Invoke-WebRequest -Uri http://127.0.0.1:8001/api/assess -Method Post -ContentType application/json -Body $body
```

Expected HTTP status: 400 (missing `question_id`). A successful grading request also requires Part B's upstream services: Group 2 controller at `MPLAB_CONTROLLER_URL` (default port 8000) and either Group 4 lecturer API via `MPLAB_LECTURER_URL` (default port 8002) or `MPLAB_GRADING_MODE=storage` for local development.

Tests (no network needed):

```powershell
python -m unittest services.assessment.tests.test_server -v
python -m pytest services/assessment/tests -q
```

See [INTERFACE.md](INTERFACE.md) for exact request/response fields, HTTP errors, environment variables, student results, and the Group 6 integration contract. Group 6 should use a client timeout of at least 65 seconds.
