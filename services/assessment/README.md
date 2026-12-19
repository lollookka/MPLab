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