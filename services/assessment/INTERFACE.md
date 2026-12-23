# Group 5 Assessment API — v1

Group 6 calls Group 5 to assess a student's source code. Group 5 obtains lecturer grading rules from Group 4 through Part B, then runs test cases through the Group 2 controller. This is a synchronous HTTP API.

## Endpoint

`POST http://127.0.0.1:8001/api/assess`

The port is configured using `MPLAB_ASSESSMENT_PORT` (default `8001`). When deployed on the faculty VM, use the VM host instead of `127.0.0.1` and arrange routing/access with the integration team; the provided server binds to loopback by default.

Use header `Content-Type: application/json`.

Request example:

```json
{"question_id": 1, "source_code": "print(1)", "submission_id": "sub-123"}
```

- `question_id`: required positive integer (not a boolean)
- `source_code`: required string (may be empty)
- `submission_id`: optional JSON value, echoed in the response
- Maximum request size: 2 MiB; Content-Length required

## Response

HTTP `200` returns the assessment result from Parts A/B, for example:

```json
{
  "question_id": 1,
  "max_mark": 10,
  "passed": 2,
  "total": 3,
  "score": 6.67,
  "results": [
    {"test_case_id": 1, "passed": true, "is_hidden": false, "status": "success"}
  ],
  "submission_id": "sub-123"
}
```

`submission_id` is only present if supplied in the request.

`POST /api/assess?student=true` runs `sanitize_results_for_student()` before responding, so failed hidden tests do not expose expected or actual output. If omitted, `student=false` is used. Only `true` and `false` are valid flag values. Group 6 should request student view when showing results to students. This flag is not authentication; restrict lecturer/full-view access during integration and deployment.

## Error responses

Every error has JSON shape `{"error": "message"}`.

| HTTP | When |
| --- | --- |
| 400 | Bad JSON, incorrect/missing request fields, assessment validation issue |
| 404 | Unknown route, or grading for the question not found |
| 502 | Group 4 grading service or Group 2 execution controller failed |
| 503 | Execution controller busy (Part B retries once) |
| 500 | Unexpected server error |

## Dependencies and settings

- Part B function: `services.assessment.service.assess_question(question_id, source_code)`
- Group 2 controller: `MPLAB_CONTROLLER_URL` (default `http://127.0.0.1:8000`), timeout at least 65 seconds
- Group 4 lecturer API: `MPLAB_LECTURER_URL` (default `http://127.0.0.1:8002`)
- `MPLAB_GRADING_MODE=http` in normal integration, or `storage` locally before Group 4 grading HTTP is ready
- Group 6 HTTP client timeout: at least **65 seconds** as specified in the group task document. Longer may be needed when there are multiple test cases; coordinate with Group 6.

Future v1.1 fields (extra per-test context, compile-stop, richer result JSON) require agreement with Group 6 and should not block this v1 pull request.

## Run and test

From repository root:

```powershell
python -m services.assessment.server
python -m unittest services.assessment.tests.test_server -v
```

In a second PowerShell terminal:

```powershell
$body = @{ question_id = 1; source_code = 'print(1)' } | ConvertTo-Json
Invoke-RestMethod -Uri 'http://127.0.0.1:8001/api/assess?student=true' -Method Post -ContentType 'application/json' -Body $body
```

For a real 200 response, the controller and lecturer services (or local grading storage) must also be available. Invalid-request 400 tests can run independently.
