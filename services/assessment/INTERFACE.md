
# Group 5 Assessment API - v1

This document explains how Group 6 can connect to our automated assessment module.

Group 6 sends the student's code and question ID to our HTTP server. The server then uses Part B to get the grading information from Group 4 and execute the code through Group 2. Part A checks the results and calculates the marks.

After that, the server returns the assessment results to Group 6.

## 1. API Endpoint

The assessment server uses this endpoint:

```text
POST http://127.0.0.1:8001/api/assess
```

The default port is `8001`, but it can be changed using `MPLAB_ASSESSMENT_PORT`.

The server runs on localhost by default. For faculty VM deployment, the host address and access settings need to be arranged with the integration team.

Requests must use this header:

```text
Content-Type: application/json
```

## 2. Request Format

Group 6 sends a JSON request containing the question ID and student code.

Example:

```json
{
  "question_id": 1,
  "source_code": "print(1)",
  "submission_id": "sub-123"
}
```

The fields are:

- `question_id` - Required positive integer. Boolean values are not accepted.
- `source_code` - Required string. An empty string is allowed.
- `submission_id` - Optional JSON value. It will be included in the response if provided.

The maximum request size is 2 MiB, and the request must include `Content-Length`.

If the request contains invalid or missing required data, the server returns HTTP 400.

## 3. Response Format

When the assessment is successful, the server returns HTTP 200 with the results in JSON format.

Example:

```json
{
  "question_id": 1,
  "overall_status": "graded",
  "max_mark": 10,
  "passed": 2,
  "total": 3,
  "score": 6.67,
  "compile_stderr": null,
  "graded_at": "2026-12-30T07:00:00Z",
  "results": [
    {
      "test_case_id": 1,
      "passed": true,
      "is_hidden": false,
      "status": "success",
      "stdin": "",
      "expected_stdout": "1\n",
      "actual_stdout": "1\n",
      "stderr": "",
      "exit_code": 0,
      "execution_time_ms": 12
    },
    {
      "test_case_id": 3,
      "passed": false,
      "is_hidden": false,
      "status": "success",
      "stdin": "2\n",
      "expected_stdout": "4\n",
      "actual_stdout": "3\n",
      "stderr": "",
      "exit_code": 0,
      "execution_time_ms": 11,
      "message": "Output did not match expected result."
    }
  ],
  "submission_id": "sub-123"
}
```

The response includes:

- `question_id` - ID of the assessed question.
- `overall_status` - `graded` or `compile_error`.
- `max_mark` - Maximum marks for the question.
- `passed` - Number of test cases passed.
- `total` - Total number of test cases (always matches `results.length`).
- `score` - Marks obtained by the student.
- `compile_stderr` - Compiler or syntax error text when `overall_status` is `compile_error`, otherwise `null`.
- `graded_at` - UTC timestamp when grading finished.
- `results` - One object per test case (see below).
- `submission_id` - Included only when provided in the request.

Each result object includes:

- `test_case_id`, `passed`, `is_hidden`, `status` (Group 6 stores this as `execute_status`).
- `stdin`, `expected_stdout`, `actual_stdout`, `stderr`, `exit_code`, `execution_time_ms`.
- `message` - Present when the test did not pass.

### Compile errors

On the first `compile_error`, remaining tests are not executed. The response still contains one row per test case:

- The failing row has real `stderr` from the controller.
- Skipped rows use `status` `compile_error`, `passed` false, `actual_stdout` and `stderr` null, and `message` `Not run: code did not compile`.
- Top-level `overall_status` is `compile_error`, `passed` is 0, `score` is 0, and `compile_stderr` carries the compiler output once.

Group 6 can use this information to save and display the assessment results.

## 4. Student Results

The API supports a student view.

To request it, use:

```text
POST /api/assess?student=true
```

This calls `sanitize_results_for_student()` before returning the results.

For hidden tests, `stdin`, `expected_stdout`, `actual_stdout`, and `stderr` are removed from the student response (failed hidden cases still use a generic `message`).

Group 6 may call without `?student=true` and apply masking in `services/submissions` instead.

Only `true` and `false` are accepted for the student flag. If the flag is missing, the default is `false`.

Group 6 should use `student=true` when showing assessment results to students.

The student flag is not an authentication system, so access to full grading results must also be controlled during integration and deployment.

## 5. Error Handling

The server returns different HTTP status codes depending on the problem.

Error responses use this JSON format:

```json
{
  "error": "message"
}
```

| HTTP Status | Meaning |
|-------------|---------|
| 200 | Assessment completed successfully |
| 400 | Invalid JSON, missing fields, or invalid assessment data |
| 404 | Question not found or unknown endpoint |
| 502 | Problem connecting to Group 2 or Group 4 |
| 503 | Execution controller is busy |
| 500 | Unexpected server error |

For example, if `question_id` is missing, the server returns HTTP 400 instead of trying to assess the code.

This helps other modules identify what went wrong.

## 6. Connection to Other Modules

Part C works with the existing assessment functions and other MPLab services.

### Part A - Grading Logic

Part A checks the output of each test case and calculates the final marks.

### Part B - Platform Connection

Part B provides:

```python
assess_question(question_id, source_code)
```

This function is located in:

```text
services/assessment/service.py
```

It connects the grading functions with the execution controller and lecturer grading data.

### Group 2 - Execution Controller

The controller receives the submitted code and runs it using the selected programming language.

Default address:

```text
http://127.0.0.1:8000
```

Environment variable:

```text
MPLAB_CONTROLLER_URL
```

### Group 4 - Lecturer Service

Group 4 provides the questions, test cases, and grading information.

Default address:

```text
http://127.0.0.1:8002
```

Environment variable:

```text
MPLAB_LECTURER_URL
```

### Group 6 - Student Submissions

Group 6 sends assessment requests to our HTTP server and receives the grading results.

Group 6 should use an HTTP timeout of at least 65 seconds. If a question has multiple test cases, a longer timeout may be needed.

## 7. Environment Settings

The assessment module supports these settings:

| Variable | Description |
|----------|-------------|
| `MPLAB_ASSESSMENT_PORT` | HTTP server port, default 8001 |
| `MPLAB_CONTROLLER_URL` | Group 2 controller address |
| `MPLAB_LECTURER_URL` | Group 4 lecturer service address |
| `MPLAB_GRADING_MODE` | Selects HTTP or local storage mode |
| `MPLAB_EXECUTE_TIMEOUT_SECONDS` | Timeout for execution requests |

For normal integration, use:

```text
MPLAB_GRADING_MODE=http
```

For local development, we can use:

```text
MPLAB_GRADING_MODE=storage
```

The storage mode allows testing with local lecturer question storage before the Group 4 HTTP service is ready.

## 8. Running the Server

Open PowerShell and go to the MPLab project root folder.

Run:

```powershell
python -m services.assessment.server
```

The server will listen on port 8001 unless another port is configured.

## 9. Testing the API

Open a second PowerShell window.

Send an assessment request:

```powershell
$body = @{
    question_id = 1
    source_code = 'print(1)'
} | ConvertTo-Json

Invoke-RestMethod -Uri 'http://127.0.0.1:8001/api/assess?student=true' -Method Post -ContentType 'application/json' -Body $body
```

To receive HTTP 200, the required grading and execution services must also be available.

For a basic validation test, we can leave out `question_id` and check whether the server returns HTTP 400.

## 10. Unit Tests

Run the HTTP API tests from the project root:

```powershell
python -m unittest services.assessment.tests.test_assessment_server -v
```

To run the complete assessment test suite:

```powershell
python -m pytest services/assessment/tests -q
```

The HTTP server unit tests use mocked assessment functions, so the live controller is not required.

## 11. Version

Response fields in Section 3 match the Group 6 `save_assessment` contract on `main` (overall status, compile stderr, per-test I/O, compile-stop with placeholder rows).
