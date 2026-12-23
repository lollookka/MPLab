# `question_storage.py` — Interface for Group 4 Developers

**Owner:** Liang Bohao  
**Used by:** `question_service.py` (Keertti), `question_queries.py` (Sanchay)  
**Status:** Storage, validation, service, queries and HTTP API implemented. See [`question_validation.py`](#question_validationpy), [`question_service.py`](#question_servicepy), [`question_queries.py`](#question_queriespy) and [`server.py` (HTTP API)](#serverpy-http-api) at the end of this file.

This module saves and loads questions and test cases in SQLite (schema: README Section 7). It **does not validate input**. Run validation first. Storage passes values such as `language="Python3"` or `sort_order=-1` straight to the database. It rejects only what the database rejects: `None` in a required field, or a test case for a question that doesn't exist.

The question management component follows an **archive-first policy**. Questions should be archived instead of permanently deleted when they are no longer available for new submissions. Archived questions must remain retrievable so existing submissions can still access their original questions.

## Setup

```python
from services.lecturer.question_storage import (
    QuestionStorage, StorageError, NotFoundError,
    QuestionNotFoundError, TestCaseNotFoundError,
)

storage = QuestionStorage()              # uses $MPLAB_DB, else $MPLAB_LECTURER_DB (legacy), else services/lecturer/lecturer_questions.db
storage = QuestionStorage("/tmp/x.db")   # explicit file
storage = QuestionStorage(":memory:")    # in-memory, for tests
```

**Database path**, in order of priority: the `db_path` argument, then `MPLAB_DB` (the one shared MPLab SQLite file, agreed by the class), then `MPLAB_LECTURER_DB` (legacy name, still supported), then the default file `services/lecturer/lecturer_questions.db`.

`QuestionStorage(db_path: str | None = None)` creates the tables if they don't exist (`init_db()` is idempotent and runs automatically). Each call opens its own connection with `PRAGMA foreign_keys = ON`, so you can share one instance across requests. The `pytest` fixture `storage` in `tests/conftest.py` gives you a fresh temporary DB.

**Database migration:** Existing question records must remain available after the archive field is introduced. Existing questions should default to `is_archived=False` during migration. The migration must preserve existing question IDs and test cases. This happens automatically: creating a `QuestionStorage` on an older database file adds the column. In the same way, a database without `max_mark` gets a nullable `max_mark` column; existing questions get `max_mark=None`, and their IDs and test cases are preserved.

## Return formats

**Question dict**

```python
{
    "id": 1,
    "title": "Add Two Numbers",
    "description": "Read two numbers and print their sum.",
    "language": "python",
    "max_mark": 10,          # int, or None if not set
    "is_archived": False,
    "created_at": "2026-12-05T13:45:00+00:00",   # ISO 8601 UTC string
    "updated_at": "2026-12-05T13:45:00+00:00",
    # "test_cases": [...]  only where stated below
}
```

`is_archived` is a Python bool:
- `False`: The question is active and available for new submissions.
- `True`: The question is archived and unavailable for new submissions.

`max_mark` (agreed with Group 5) is the question's maximum mark, a positive integer, returned in the grading response. Storage stores it as given and does not validate it; `validate_question` requires it.

**Test-case dict**

```python
{
    "id": 10,
    "question_id": 1,
    "stdin": "5 10\n",
    "expected_stdout": "15\n",
    "is_hidden": False,      # always a Python bool
    "sort_order": 1,
}
```

Test-case lists are always ordered by `sort_order`, then `id`.

Test-case IDs are AUTOINCREMENT: the ID of a deleted test case is never given out again, so test cases created by `update_question(..., test_cases=[...])` always get new IDs. This holds for databases created with the current schema; SQLite cannot add AUTOINCREMENT to an existing table, so an older database file must be recreated to get it.

## Errors

All errors are subclasses of `StorageError`. Raw `sqlite3` errors never reach callers, and neither do `OverflowError` (an integer too large for SQLite, e.g. `max_mark=2**63`) or `UnicodeEncodeError` (text SQLite cannot store, e.g. a lone surrogate): both become `StorageError`.

| Exception | When | Suggested HTTP |
|---|---|---|
| `QuestionNotFoundError` (`.question_id`) | Question ID does not exist | 404 |
| `TestCaseNotFoundError` (`.test_case_id`) | Test-case ID does not exist | 404 |
| `NotFoundError` | Base of the two above, so `except NotFoundError` catches both | 404 |
| `StorageError` | Any other DB failure: file can't be opened, corrupt DB, a required field is `None`/missing, a foreign-key violation, an integer too large for SQLite, text that cannot be encoded. The original exception is in `.__cause__` | 500 (or 400 if validation was skipped) |

Catch `NotFoundError` **before** `StorageError`.

## Functions

### Questions

| Method | Parameters | Returns | Raises |
|---|---|---|---|
| `create_question(title, description, language, test_cases=None, max_mark=None)` | `title: str`, `description: str`, `language: str`, `test_cases: list[dict] \| None` (each with `stdin`, `expected_stdout`, `is_hidden`, `sort_order`), `max_mark: int \| None` | Question dict **with** `test_cases`. New questions default to `is_archived=False`. Atomic: if any test case fails, nothing is saved | `StorageError` |
| `get_question(question_id, include_test_cases=False, include_hidden=False)` | `question_id: int`, `include_test_cases: bool`, `include_hidden: bool` (filters hidden test cases out of the list) | Question dict, including archived questions. `test_cases` included only if `include_test_cases=True` | `QuestionNotFoundError`, `StorageError` |
| `list_questions(include_archived=False)` | `include_archived: bool` | `list[question dict]` ordered by `id`, without test cases. Excludes archived questions by default; includes them when `True`. `[]` if none | `StorageError` |
| `update_question(question_id, *, title=None, description=None, language=None, max_mark=None, test_cases=None)` | Keyword-only; `None` = leave unchanged. `test_cases`: list of dicts (`stdin`, `expected_stdout`, `is_hidden`, `sort_order`) that **replaces** all of the question's test cases | Updated question dict (no `test_cases`). ID never changes, `updated_at` refreshed. If `test_cases` is omitted or `None`, existing test cases are **not** touched. If given, details and replacement test cases are written in **one transaction**: if any part fails, both stay unchanged. Replacement test cases get new IDs | `QuestionNotFoundError`, `StorageError` |
| `archive_question(question_id)` | `question_id: int` | Updated question dict with `is_archived=True`. Does not delete the question or its test cases. Archiving an already archived question (or unarchiving an active one) changes nothing; `updated_at` is refreshed only when the status changes | `QuestionNotFoundError`, `StorageError` |
| `unarchive_question(question_id)` | `question_id: int` | Updated question dict with `is_archived=False` | `QuestionNotFoundError`, `StorageError` |
| `delete_question(question_id)` | `question_id: int` | `None`. Permanent deletion is only permitted after confirming that no submissions reference the question. Use archiving instead for questions with existing submissions | `QuestionNotFoundError`, `StorageError` |

### Test cases

| Method | Parameters | Returns | Raises |
|---|---|---|---|
| `add_test_case(question_id, stdin, expected_stdout, is_hidden, sort_order)` | `int, str, str, bool, int` | Test-case dict | `QuestionNotFoundError`, `StorageError` |
| `get_test_case(test_case_id)` | `test_case_id: int` | Test-case dict | `TestCaseNotFoundError`, `StorageError` |
| `list_test_cases(question_id, include_hidden=False)` | `question_id: int`, `include_hidden: bool` | `list[test-case dict]` in `sort_order`. `[]` if the question has none | `QuestionNotFoundError`, `StorageError` |
| `update_test_case(test_case_id, *, stdin=None, expected_stdout=None, is_hidden=None, sort_order=None)` | Keyword-only; `None` = leave unchanged (`""` is a real value) | Updated test-case dict. `question_id` cannot be changed | `TestCaseNotFoundError`, `StorageError` |
| `delete_test_case(test_case_id)` | `test_case_id: int` | `None` | `TestCaseNotFoundError`, `StorageError` |

### Other

| Method | Purpose |
|---|---|
| `init_db()` | Create tables/index if missing. Runs automatically in the constructor |
| `close()` | Close the connection kept for a `":memory:"` DB. Does nothing for file DBs |

## Notes for callers

- **Hidden test cases:** Hidden cases are excluded by default. Group 5's authorised grading service must explicitly pass `include_hidden=True`, for example `get_question(question_id, include_test_cases=True, include_hidden=True)` or `list_test_cases(question_id, include_hidden=True)`. Student-facing endpoints must never expose hidden expected outputs. Raw storage responses contain internal fields and must not be returned directly to students without filtering. `get_test_case()` returns a complete internal record, including `expected_stdout`, and must not be exposed directly through a student-facing endpoint. The storage layer alone is not an API security boundary.
- **Archived questions:** Use `archive_question(question_id)` to make a question unavailable for new submissions without deleting its record. Use `unarchive_question(question_id)` to make it active again.
- **Retrieving archived questions:** `get_question()` must retrieve archived questions by their original question ID. Do not block retrieval simply because a question is archived.
- **Exercise listing:** `list_questions()` excludes archived questions by default. Use `list_questions(include_archived=True)` when archived questions should also be displayed.
- **Existing submissions:** Existing submissions must retain their original `question_id` and be able to retrieve the corresponding question, including when it is archived. Archiving must not delete or modify the question ID, question record, or associated test cases.
- **New submissions:** The submission service must reject new submissions for archived questions. This check must be coordinated with Group 6 because the submission service is responsible for accepting submissions.
- **Permanent deletion:** Permanent deletion is separate from archiving. A question must not be permanently deleted while submissions still reference it. The submission service must confirm that no submissions reference the question before permanent deletion is allowed. The exact permanent-deletion and retention policy must be agreed with Group 6 before implementation.
- **Replacing all test cases of a question on `PUT`:** Call `update_question(question_id, ..., test_cases=[...])`. The question details and the replacement test cases are saved in the same transaction; leave `test_cases` out to keep the existing ones.

---

## `question_validation.py`

**Owner:** Liang Bohao. Call it **before** storage; storage does not validate.

```python
from services.lecturer.question_validation import (
    ValidationError, validate_question, validate_question_update, validate_test_case,
    SUPPORTED_LANGUAGES,
)
```

| Function | Use for | Checks |
|---|---|---|
| `validate_question(data)` | Create | Every field required: `title`, `description`, `language`, `max_mark`, `test_cases` (at least one, each checked like `validate_test_case`) |
| `validate_question_update(data)` | Update | Only the fields sent. At least one of `title`, `description`, `language`, `max_mark`, `test_cases` must be sent. A field sent as `None` is an error: leave it out to keep the current value |
| `validate_test_case(data)` | One test case | `stdin`, `expected_stdout`, `is_hidden`, `sort_order`, all required |

Each returns `data` unchanged when valid, so `data = validate_question(data)` works. Unknown fields are ignored (not checked, not removed); pass only known fields on to storage.

**Rules (agreed with Group 5)**

| Field | Rule |
|---|---|
| `title`, `description` | Non-empty string; whitespace-only counts as empty |
| `language` | Exactly one of `c`, `cpp`, `java`, `python`, `javascript`, `go`, `ruby`, `php`, `haskell`, `prolog` (lowercase, no spaces) |
| `max_mark` | Positive integer. `True`, `10.0`, `"10"`, `0`, negatives are rejected |
| `test_cases` | List with at least one test case |
| `stdin`, `expected_stdout` | String; `""` is allowed |
| `is_hidden` | `True` or `False` only (not `0`/`1`/`"true"`) |
| `sort_order` | Positive integer; `True` is rejected |

**Errors:** `ValidationError` (a `ValueError`) is raised with **all** problems, not just the first. `exc.errors` is a list of `{"field", "message"}` dicts. Fields inside a question's test cases are named `test_cases[<index>].<field>`; if `data` is not a dict (or an update has no known field) the field is `"data"`. Suggested HTTP status: **400**.

```python
try:
    validate_question(data)
except ValidationError as exc:
    exc.errors
    # [{"field": "language", "message": "must be one of: c, cpp, java, ..."},
    #  {"field": "test_cases[1].is_hidden", "message": "must be a boolean"}]
```

Messages: `is required`, `must be a string`, `must not be empty`, `must be one of: ...`, `must be a positive integer`, `must be a boolean`, `must be a list`, `must contain at least one test case`, `must be an object`, `must contain at least one of: ...`.

---

## `question_service.py`

**Owner:** Keertti. Validates input, then calls storage. Each function takes an optional `storage: QuestionStorage` (default: a new `QuestionStorage()`).

| Function | Returns |
|---|---|
| `create_question(data)` | Question dict **with** `test_cases`. `data` must pass `validate_question`; unknown fields are ignored |
| `update_question(question_id, data)` | Updated question dict (no `test_cases`). `data` must pass `validate_question_update`; a `test_cases` list replaces all test cases in the same transaction |
| `archive_question(question_id)` | Question dict with `is_archived=True` |
| `unarchive_question(question_id)` | Question dict with `is_archived=False` |

**Errors:**

| Exception | When | Suggested HTTP |
|---|---|---|
| `ValidationError` | Invalid `data`, or `question_id` is not a positive integer | 400 |
| `QuestionServiceNotFoundError` | Question ID does not exist | 404 |
| `QuestionServiceDatabaseError` | Any `StorageError`, e.g. a `max_mark` that passes validation but is too large for SQLite (`2**63`) | 500 |

Both service errors subclass `QuestionServiceError`; the storage error is in `.__cause__`.

---

## `question_queries.py`

**Owner:** Sanchay. Read-only views. Each function takes an optional `storage: QuestionStorage`. Storage errors (`QuestionNotFoundError`, `StorageError`) pass through unchanged.

| Function | Returns |
|---|---|
| `list_questions(include_archived=False)` | `list[question dict]` without test cases, each with `test_case_count` |
| `get_question_for_student(question_id)` | Question dict with visible `test_cases` and `hidden_test_count` |
| `get_question_for_lecturer(question_id)` | Question dict with **all** `test_cases`, hidden ones included |
| `get_grading(question_id)` | `{"question_id", "language", "max_mark", "test_cases"}` with **all** test cases (for Group 5) |

**`test_case_count`** (`list_questions`): number of test cases of the question, **hidden ones included**. `0` if it has none.

**Student view** (`get_question_for_student`):

```python
{
    "id": 1,
    "title": "Add Two Numbers",
    # ... other question fields ...
    "test_cases": [            # visible test cases only, in full
        {"id": 10, "question_id": 1, "stdin": "5 10\n",
         "expected_stdout": "15\n", "is_hidden": False, "sort_order": 1},
    ],
    "hidden_test_count": 1,    # number of hidden test cases; 0 if none
}
```

- Visible test cases keep `expected_stdout`, so students can check their output against them.
- Hidden test cases are removed **completely**: no ID, input or expected output appears anywhere in the response. Only their number is given.
- This is the only function whose result may be returned to students. Do not return `get_question_for_lecturer` or `get_grading` results to students.

---

## `server.py` (HTTP API)

Standard library only (`ThreadingHTTPServer`). Handlers parse the request, call `question_service` / `question_queries`, and return JSON. No SQL or validation rules live here.

### How to run

From the repository root:

```powershell
python -m services.lecturer.server
```

| Setting | Value |
|---|---|
| Address | `127.0.0.1` only (not configurable) |
| Port | `MPLAB_LECTURER_PORT`, default **8002** (Group 5's `grading_client.py` default). Must be 1–65535 |
| Database | `MPLAB_DB`, then `MPLAB_LECTURER_DB`, then the default file (see top of this file) |
| Request body limit | 1 MB (1,048,576 bytes), same as nginx `client_max_body_size 1m` |
| Logs | Requests and error details go to stderr |

In code (tests): `make_server(port=0, storage=QuestionStorage(path))` returns a server that is not started yet; `server.server_port` is the port picked; run `server.serve_forever()` in a thread and stop with `server.shutdown()`.

### Routes

| Method | Path | Calls | Success |
|---|---|---|---|
| GET | `/api/questions` | `list_questions(include_archived=...)` | 200, plain JSON list, each item with `test_case_count`. Only exactly `?include_archived=true` includes archived questions |
| POST | `/api/questions` | `create_question(body)` | 201, the created question with `test_cases`; `Location: /api/questions/{id}` |
| GET | `/api/questions/{id}` | `get_question_for_student` | 200, student view: visible test cases in full, `hidden_test_count` |
| GET | `/api/questions/{id}?include_hidden=true` | `get_question_for_lecturer` | 200, lecturer view: all test cases. Any other value of `include_hidden` gives the student view |
| PUT | `/api/questions/{id}` | `update_question(id, body)` | 200, the updated question (no `test_cases`) |
| POST | `/api/questions/{id}/archive` | `archive_question` | 200, the updated question. No body needed; a body is ignored |
| POST | `/api/questions/{id}/unarchive` | `unarchive_question` | 200, the updated question. No body needed; a body is ignored |
| GET | `/api/questions/{id}/grading` | `get_grading` | 200, `{"question_id", "language", "max_mark", "test_cases"}`, all test cases. Group 5 only |
| OPTIONS | any route above | — | 204, CORS preflight (no CORS headers on the grading route) |
| DELETE | `/api/questions/{id}` | — | 405, `Permanent deletion is not available. Archive the question instead.` |

`{id}` must be a positive integer written in plain digits without leading zeros, at most 2^63 − 1. Paths are matched exactly: a trailing slash or extra segment is an unknown route (404).

### Errors

Always JSON. `errors` is present **only** for validation errors:

```json
{"message": "Validation failed", "errors": [{"field": "test_cases[0].is_hidden", "message": "must be a boolean"}]}
```

| Status | `message` | When |
|---|---|---|
| 400 | `Validation failed` (+ `errors`) | `ValidationError` from the service |
| 400 | `Request body must be valid JSON` | Body is empty, not UTF-8, or not valid JSON (POST create, PUT) |
| 400 | `Request body must be a JSON object` | Body is valid JSON but not an object, e.g. a list |
| 400 | `Invalid question ID` | `{id}` is not a positive integer (`abc`, `0`, `-1`, `01`, `1.5`, too large) |
| 400 | `Invalid Content-Length header` / `Request body must be sent with Content-Length` | Malformed `Content-Length`, or a chunked body |
| 404 | `Question {id} not found` | `QuestionServiceNotFoundError` or storage `NotFoundError` |
| 404 | `Not found` | Unknown route |
| 405 | `Method {METHOD} is not allowed` | Wrong method for the route; the `Allow` header lists the right ones. `DELETE` on a question uses the deletion message above |
| 413 | `Request body is larger than 1 MB` | `Content-Length` over 1,048,576 |
| 500 | `Internal server error` | `QuestionServiceDatabaseError`, `StorageError` or any unexpected exception. The traceback is logged to stderr and **never** returned |

### CORS and headers

- `Access-Control-Allow-Origin: *` on every response, errors included, **except** any response for `/api/questions/{id}/grading`.
- `OPTIONS` returns `Access-Control-Allow-Methods: GET, POST, PUT, OPTIONS` and `Access-Control-Allow-Headers: Content-Type`.
- Every response has `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`. The `Server` header does not show the Python version.

### nginx

nginx already sends `/api/` to the execution controller (port 8000). It must send `/api/questions` to **127.0.0.1:8002**, and must **block `/api/questions/{id}/grading` from outside**: that route returns every hidden test case. Group 5 calls it directly on 127.0.0.1:8002, not through nginx.

```nginx
# Regex locations win over prefix locations, so this is checked first.
location ~* ^/api/questions/.*/grading {
    return 404;
}

location /api/questions {
    proxy_pass http://127.0.0.1:8002;
    client_max_body_size 1m;
}
```

### Security notes

- The default `GET /api/questions/{id}` never contains hidden test data (tested).
- `?include_hidden=true`, `POST`, `PUT` and archive/unarchive have **no access control yet**. Anyone who can reach the API through nginx can read hidden test cases with `?include_hidden=true` or change questions. Lecturer authentication must be agreed and added before deployment to students.

