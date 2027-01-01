
# Automated Assessment (Group 5)

This module checks student code using the test cases given by the lecturer. It runs the code through Group 2's execution controller, compares the output with the expected results, and calculates the marks. The assessment results can then be used by Group 6 for student submissions.

## Phase A - Core Assessment

Phase A handles the main grading process.

- `compare.py` - Compares the program output with the expected output. It also handles line ending differences.
- `validation.py` - Checks that `max_mark` is a positive integer and that the question has test cases.
- `assessor.py` - Runs the test cases, checks the results, and calculates the total score.
- `tests/` - Contains unit tests for the assessment functions without needing the controller or lecturer service.

Invalid grading information will raise `AssessmentValidationError`, which is a subclass of `ValueError`.

## Run Tests

From the project root folder:

```powershell
python -m pytest services/assessment/tests -q
```

## Grading Input Format

The grading information is provided by Group 4.

Example:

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

The grading data includes the question ID, programming language, maximum marks, and test cases.

Each test case contains the expected output and other information needed for assessment.

## Assessment Output Format

After checking the student code, the module returns the assessment results.

Example:

```json
{
  "question_id": 1,
  "overall_status": "graded",
  "passed": 1,
  "total": 1,
  "max_mark": 10,
  "score": 10.0,
  "compile_stderr": null,
  "graded_at": "2026-12-30T07:00:00Z",
  "results": [
    {
      "test_case_id": 10,
      "passed": true,
      "is_hidden": false,
      "status": "success",
      "stdin": "",
      "expected_stdout": "1\n",
      "actual_stdout": "1\n",
      "stderr": "",
      "exit_code": 0,
      "execution_time_ms": 5
    }
  ]
}
```

The result includes overall status, compile stderr when applicable, graded timestamp, score, and one row per test case with execution details.

On the first `compile_error`, later tests are not executed; placeholder rows keep `total` aligned with `results` (see `INTERFACE.md`).

For hidden tests, `sanitize_results_for_student()` removes I/O fields from the student view.

## Project Phases

| Phase | Main Work |
|-------|-----------|
| A | Core grading functions and unit tests |
| B | Connect the assessment module to Group 2 and Group 4 |
| C | Create the HTTP API for Group 6 and document the interface |

## Phase B - Platform Connection

Phase B connects the grading functions to the other parts of MPLab.

- `execute_client.py` sends code to Group 2's `POST /api/execute` endpoint.
- `grading_client.py` gets the test cases and grading information from Group 4.
- `service.py` provides the `assess_question(question_id, source_code)` function, which connects the grading process with the other services.

The Group 4 HTTP grading endpoint is still pending final integration.

For local development, we can use `MPLAB_GRADING_MODE=storage`. This allows the module to read grading information through `QuestionStorage()` without needing the Group 4 HTTP server.

The storage module uses `MPLAB_LECTURER_DB` and includes hidden test cases when getting grading data.

## Environment Variables

These settings are used to configure the assessment module.

| Variable | Default | Description |
|----------|---------|-------------|
| `MPLAB_CONTROLLER_URL` | `http://127.0.0.1:8000` | Group 2 execution controller address |
| `MPLAB_EXECUTE_TIMEOUT_SECONDS` | `65.0` | Timeout for code execution requests |
| `MPLAB_LECTURER_URL` | `http://127.0.0.1:8002` | Group 4 lecturer service address |
| `MPLAB_GRADING_MODE` | `http` | Use `http` or `storage` mode |
| `MPLAB_LECTURER_DB` | Lecturer storage default | Database used for question storage |
| `MPLAB_RUN_INTEGRATION` | Not set | Set to `1` to enable live integration tests |

The execution timeout must be at least 65 seconds.

## Controller Error Handling

If Group 2's execution controller returns HTTP 503, `execute_code()` will retry once after a short delay of 0.5 seconds by default.

If the second attempt also fails, it raises `ControllerBusyError`.

Group 6 can decide whether to add more retry handling or a queue system later.

## Testing Phase B

Run the assessment tests in PowerShell:

```powershell
$env:PYTHONPATH="."
python -m pytest services/assessment/tests -q
```

To run the live integration test:

```powershell
$env:MPLAB_RUN_INTEGRATION="1"
python -m pytest services/assessment/tests/test_integration.py -q
Remove-Item Env:MPLAB_RUN_INTEGRATION
```

For Linux or Bash:

```bash
PYTHONPATH=. python -m pytest services/assessment/tests -q
MPLAB_RUN_INTEGRATION=1 python -m pytest services/assessment/tests/test_integration.py -q
```

The live integration test needs the related services to be running.

## Phase C - Assessment HTTP API

Part C adds an HTTP server for the assessment module. It receives requests containing a question ID and student code, then calls the existing assessment functions to check the submission.

After the assessment is completed, the server returns the marks and test results in JSON format.

This allows Group 6 to use our grading module through an HTTP request.

### Starting the Server

From the project root folder, run:

```powershell
python -m services.assessment.server
```

The server uses port 8001 by default.

API endpoint:

```text
POST http://127.0.0.1:8001/api/assess
```

The port can be changed using `MPLAB_ASSESSMENT_PORT`.

By default, the server only listens on localhost. When deploying to the faculty VM, the connection and routing need to be arranged with the integration team.

### Request Format

The server accepts JSON data with the following fields:

- `question_id` - Required positive integer.
- `source_code` - Required string containing the student's program.
- `submission_id` - Optional value used to identify the submission.

The server also supports `?student=true` to hide the details of failed hidden test cases.

### Testing the HTTP Server

We can test an invalid request without running the other services.

First, start the server:

```powershell
python -m services.assessment.server
```

Open another PowerShell window and run:

```powershell
$body = @{ source_code = 'print(1)' } | ConvertTo-Json

Invoke-WebRequest -Uri 'http://127.0.0.1:8001/api/assess' -Method Post -ContentType 'application/json' -Body $body
```

The expected HTTP status is `400` because the request does not contain `question_id`.

A successful grading request also needs Group 2's controller and Group 4's lecturer service, or the local storage mode.

### Running Part C Tests

Run the HTTP server unit tests:

```powershell
python -m unittest services.assessment.tests.test_assessment_server -v
```

Run all assessment tests:

```powershell
python -m pytest services/assessment/tests -q
```

These unit tests do not need a live network connection.

## API Documentation

More information about the HTTP API can be found in [INTERFACE.md](INTERFACE.md).

It explains the request and response formats, error handling, student results, environment settings, and how Group 6 should connect to the assessment server.

Group 6 should use a client timeout of at least 65 seconds. A longer timeout may be needed when assessing multiple test cases.
