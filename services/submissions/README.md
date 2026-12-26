# Student Submissions and Results Management

**Owner:** Group 6 (Backend: Members 4 & 5)  
**PR Partner:** Group 3 ([API_SPEC.md](../../API_SPEC.md) §5.4)  
**Development Branch:** `group6/submissions-service`

Stores student exercise submissions, calls Group 5's automated assessment service (`POST /api/assess`), persists per-test-case execution results, and provides the REST API for the student (`#/exercises`) and lecturer (`#/lecturer`) views in `frontend/`.

**Current Status:** Database schema (`schema.sql`) and v1 REST/inter-service contracts are aligned with Groups 3, 4, and 5. Service implementation and unit tests are in progress.

## 1. Cross-Group Integration Flow

1. **Frontend (Group 3)** submits code to `POST /api/submissions` with `{ student_id, question_id, language, source_code }`.
2. **Submissions (Group 6)** assigns the next sequential `attempt_number` for `(student_id, question_id)` and persists the submission with `overall_status = "not_tested"`.
3. **Submissions (Group 6)** calls **Assessment (Group 5)** synchronously at `POST /api/assess` (client timeout >= 65 s) with `{ submission_id, question_id, source_code, language, context }`.
4. **Assessment (Group 5)** fetches the question and full test suite from **Lecturer (Group 4)** (`GET /api/questions/{id}/grading`), runs each test through **Controller (Group 2)** (`POST /api/execute`), computes `score = round((passed / total) * max_mark, 2)`, and returns the assessment JSON.
5. **Submissions (Group 6)** stores `overall_status`, `passed`, `total`, `max_mark`, `score`, `compile_stderr`, `graded_at`, and all per-test `results` in SQLite. If Group 5 is unreachable (`502`/`503`/timeout), the submission stays saved as `not_tested` so no student work is lost and a lecturer can click **Run tests again** later.

## 2. Data Model (`schema.sql`)

Uses SQLite (built into Python 3's standard library — no separate database server required on the FSKTM VM).

- **`submissions`**: One row per student attempt (`id`, `student_id`, `question_id`, `attempt_number`, `language`, `source_code`, `overall_status`, `passed`, `total`, `max_mark`, `score`, `compile_stderr`, `mark`, `feedback`, `review_status`, `submitted_at`, `graded_at`, `reviewed_at`).
- **`submission_results`**: One row per evaluated test case linked via `submission_id` with `ON DELETE CASCADE` (`id`, `submission_id`, `test_case_id`, `test_index`, `passed`, `execute_status`, `exit_code`, `execution_time_ms`, `visible_to_student`, `stdin`, `expected_stdout`, `actual_stdout`, `stderr`, `message`).

> **SQLite note:** Every database connection opened by the service must execute `PRAGMA foreign_keys = ON;` before starting a transaction so foreign keys and `ON DELETE CASCADE` are enforced.

### Initialize the Database Locally

```bash
sqlite3 submissions.db < services/submissions/schema.sql
```

## 3. REST API Specification (`/api/submissions`)

All endpoints return JSON. Error responses (`400`, `404`, `500`) always include a `status` field (`"error"` / `"not_found"` / `"internal_error"`) and `message` so `frontend/js/api.js` can handle every response through a single code path.

| Method & Path                          | Consumer View                                                     | Purpose                                                                                         | Query / Body                                                                        |
| :------------------------------------- | :---------------------------------------------------------------- | :---------------------------------------------------------------------------------------------- | :---------------------------------------------------------------------------------- |
| `POST /api/submissions`                | Exercises (`Submit solution`)                                     | Save new attempt, call Group 5 `POST /api/assess`, persist results, return student-safe payload | `{ student_id, question_id, language, source_code }`                                |
| `GET /api/submissions`                 | Exercises badges, My Submissions table, Lecturer submissions list | List submissions with filters                                                                   | `?student_id=...&question_id=...&status=...&latest_only=true&include_results=false` |
| `GET /api/submissions/{id}`            | My Submissions detail, Lecturer submission review                 | Fetch single submission with `source_code`, feedback, and test results                          | `?role=student` (default) or `?role=lecturer`                                       |
| `POST /api/submissions/{id}/retest`    | Lecturer (`Run tests again`)                                      | Re-call Group 5 with stored code, replace `submission_results`, update `graded_at` and `score`  | _(empty body)_                                                                      |
| `PATCH /api/submissions/{id}/feedback` | Lecturer (`Save feedback`)                                        | Save manual `mark` (`0 <= mark <= max_mark`) and `feedback`; sets `review_status = "reviewed"`  | `{ mark, feedback }`                                                                |

### Example `POST /api/submissions` Request

```json
{
  "student_id": "22000741",
  "question_id": 7,
  "language": "go",
  "source_code": "package main\nimport \"fmt\"\nfunc main() { var a, b int; fmt.Scan(&a, &b); fmt.Println(a + b) }"
}
```

### Example Student Response (`GET /api/submissions/42?role=student`)

Hidden test cases (`visible_to_student: false`) omit `stdin`, `expected_stdout`, and `actual_stdout` on student-facing endpoints:

```json
{
  "status": "ok",
  "submission": {
    "id": 42,
    "student_id": "22000741",
    "question_id": 7,
    "attempt_number": 2,
    "language": "go",
    "source_code": "...",
    "overall_status": "graded",
    "passed": 2,
    "total": 3,
    "max_mark": 10,
    "score": 6.67,
    "compile_stderr": null,
    "mark": null,
    "feedback": null,
    "review_status": "not_reviewed",
    "submitted_at": "2026-12-08T10:15:25Z",
    "graded_at": "2026-12-08T10:15:30Z",
    "reviewed_at": null,
    "results": [
      {
        "test_case_id": 101,
        "test_index": 1,
        "passed": true,
        "execute_status": "success",
        "exit_code": 0,
        "execution_time_ms": 48,
        "visible_to_student": true,
        "stdin": "1\n",
        "expected_stdout": "2\n",
        "actual_stdout": "2\n",
        "stderr": "",
        "message": null
      },
      {
        "test_case_id": 102,
        "test_index": 2,
        "passed": false,
        "execute_status": "success",
        "exit_code": 0,
        "execution_time_ms": 51,
        "visible_to_student": false,
        "message": "Output did not match expected result."
      }
    ]
  }
}
```

## 4. Grading, Visibility & Contract Rules (v1)

- **Integer IDs:** `submission_id`, `question_id`, and `test_case_id` are positive integers matching Group 4's `Questions.id` and `Test_Cases.id`.
- **Single required language:** Each question requires one of the 10 lowercase language values in `API_SPEC.md` §4 (`"any"` is not supported in v1).
- **Dynamic `max_mark`:** Scores are computed by Group 5 as `(passed / total) * max_mark` rounded to 2 decimal places (for example, `6.67 / 10`). `score` serves as the suggested mark; `mark` stores the lecturer's final mark validated against `0 <= mark <= max_mark`.
- **Compile errors:** Group 5 stops on the first `compile_error` and returns `overall_status = "compile_error"`, `score = 0`, and `compile_stderr`. On `runtime_error` or `timeout`, Group 5 marks that test failed and continues running the remaining test cases.
- **Hidden test masking:** Full per-test details are persisted in `submission_results` so lecturers can inspect hidden tests immediately without re-running them. Student endpoints (`POST /api/submissions` and `GET /api/submissions/{id}` without `?role=lecturer`) strip `stdin`, `expected_stdout`, `actual_stdout`, and `stderr` whenever `visible_to_student` is `false` (only the generic `message` stays).
- **Unknown / archived questions:** `POST /api/submissions` checks the shared `Questions` table (`MPLAB_DB`) before saving anything. An unknown `question_id` returns `404` (`not_found`); an archived question (`is_archived = 1`) returns `409` (`error`) per Group 4's `services/lecturer/INTERFACE.md`; a `language` that differs from the question's language returns `400`.
- **Feedback validation:** `PATCH /api/submissions/{id}/feedback` requires `0 <= mark <= max_mark`. `submissions.max_mark` is copied from the question when the submission is created and refreshed by Group 5's result. If it is still `NULL`, the question's `max_mark` is used; if that is also unknown, the request is rejected with `400`.
- **No authentication:** Per `controller/DESIGN.md` §2, login is out of scope; `student_id` is supplied by the frontend (stored in `localStorage`).

## 5. Planned Layout & Workflow

```text
services/submissions/
├── README.md             # This specification and usage guide
├── schema.sql            # SQLite schema (submissions + submission_results)
├── db.py                 # SQLite connection helper (enforces PRAGMA foreign_keys = ON) & queries
├── assessor.py           # Group 5 POST /api/assess client + local mock mode for offline dev
├── server.py             # Stdlib HTTP API server (127.0.0.1, zero third-party dependencies)
└── test_submissions.py   # Unit and endpoint conformance tests (stdlib unittest)
```

### Pull Request Rules (`API_SPEC.md` §5.3–5.4)

- Develop on `group6/submissions-service` (never push directly to `main`).
- Prefix PR titles with `G6:` (e.g., `G6: Add submissions schema and API spec`).
- Tag **Group 3** to review and approve PRs modifying `services/submissions/`.
