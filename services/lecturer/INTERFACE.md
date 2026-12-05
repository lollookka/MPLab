# `question_storage.py` — Interface for Group 4 Developers

**Owner:** Liang Bohao  
**Used by:** `question_service.py` (Keertti), `question_queries.py` (Sanchay)  
**Status:** Phase 1 (storage). Validation (`question_validation.py`) is Phase 2.

This module saves and loads questions and test cases in SQLite (schema: README Section 7). It **does not validate input**. Run validation first. Storage passes values such as `language="Python3"` or `sort_order=-1` straight to the database. It rejects only what the database rejects: `None` in a required field, or a test case for a question that doesn't exist.

## Setup

```python
from services.lecturer.question_storage import (
    QuestionStorage, StorageError, NotFoundError,
    QuestionNotFoundError, TestCaseNotFoundError,
)

storage = QuestionStorage()              # uses $MPLAB_LECTURER_DB, else services/lecturer/lecturer_questions.db
storage = QuestionStorage("/tmp/x.db")   # explicit file
storage = QuestionStorage(":memory:")    # in-memory, for tests
```

`QuestionStorage(db_path: str | None = None)` creates the tables if they don't exist (`init_db()` is idempotent and runs automatically). Each call opens its own connection with `PRAGMA foreign_keys = ON`, so you can share one instance across requests. The `pytest` fixture `storage` in `tests/conftest.py` gives you a fresh temporary DB.

## Return formats

**Question dict**

```python
{
    "id": 1,
    "title": "Add Two Numbers",
    "description": "Read two numbers and print their sum.",
    "language": "python",
    "created_at": "2026-12-05T13:45:00+00:00",   # ISO 8601 UTC string
    "updated_at": "2026-12-05T13:45:00+00:00",
    # "test_cases": [...]  only where stated below
}
```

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

## Errors

All errors are subclasses of `StorageError`. Raw `sqlite3` errors never reach callers.

| Exception | When | Suggested HTTP |
|---|---|---|
| `QuestionNotFoundError` (`.question_id`) | Question ID does not exist | 404 |
| `TestCaseNotFoundError` (`.test_case_id`) | Test-case ID does not exist | 404 |
| `NotFoundError` | Base of the two above, so `except NotFoundError` catches both | 404 |
| `StorageError` | Any other DB failure: file can't be opened, corrupt DB, a required field is `None`/missing, a foreign-key violation. The original `sqlite3` error is in `.__cause__` | 500 (or 400 if validation was skipped) |

Catch `NotFoundError` **before** `StorageError`.

## Functions

### Questions

| Method | Parameters | Returns | Raises |
|---|---|---|---|
| `create_question(title, description, language, test_cases=None)` | `title: str`, `description: str`, `language: str`, `test_cases: list[dict] \| None` (each with `stdin`, `expected_stdout`, `is_hidden`, `sort_order`) | Question dict **with** `test_cases`. Atomic: if any test case fails, nothing is saved | `StorageError` |
| `get_question(question_id, include_test_cases=False, include_hidden=True)` | `question_id: int`, `include_test_cases: bool`, `include_hidden: bool` (filters hidden test cases out of the list) | Question dict, with `test_cases` only if `include_test_cases=True` | `QuestionNotFoundError`, `StorageError` |
| `list_questions()` | — | `list[question dict]` ordered by `id`, **without** test cases. `[]` if none | `StorageError` |
| `update_question(question_id, *, title=None, description=None, language=None)` | keyword-only; `None` = leave unchanged | Updated question dict (no `test_cases`). ID never changes, test cases are **not** touched, `updated_at` refreshed | `QuestionNotFoundError`, `StorageError` |
| `delete_question(question_id)` | `question_id: int` | `None`. **Also deletes its test cases (CASCADE, provisional policy)** | `QuestionNotFoundError`, `StorageError` |

### Test cases

| Method | Parameters | Returns | Raises |
|---|---|---|---|
| `add_test_case(question_id, stdin, expected_stdout, is_hidden, sort_order)` | `int, str, str, bool, int` | Test-case dict | `QuestionNotFoundError`, `StorageError` |
| `get_test_case(test_case_id)` | `test_case_id: int` | Test-case dict | `TestCaseNotFoundError`, `StorageError` |
| `list_test_cases(question_id, include_hidden=True)` | `question_id: int`, `include_hidden: bool` | `list[test-case dict]` in `sort_order`. `[]` if the question has none | `QuestionNotFoundError`, `StorageError` |
| `update_test_case(test_case_id, *, stdin=None, expected_stdout=None, is_hidden=None, sort_order=None)` | keyword-only; `None` = leave unchanged (`""` is a real value) | Updated test-case dict. `question_id` cannot be changed | `TestCaseNotFoundError`, `StorageError` |
| `delete_test_case(test_case_id)` | `test_case_id: int` | `None` | `TestCaseNotFoundError`, `StorageError` |

### Other

| Method | Purpose |
|---|---|
| `init_db()` | Create tables/index if missing. Runs automatically in the constructor |
| `close()` | Close the connection kept for a `":memory:"` DB. Does nothing for file DBs |

## Notes for callers

- **Hidden test cases:** `include_hidden=False` drops hidden test cases entirely. For the student-facing `GET /api/questions/{id}`, use it (or strip `expected_stdout` from hidden ones yourself, depending on what is agreed with Group 3). For the grading endpoint (Group 5), use `get_question(id, include_test_cases=True)`, which includes hidden test cases by default.
- **Deletion policy is not final.** It is set in one place: `_TEST_CASES_FK_ON_DELETE` at the top of `question_storage.py`. It must be agreed with the team and Group 6, whose submissions reference `question_id`.
- **Replacing all test cases of a question on `PUT`** is not a single storage call yet. Tell Liang if you need an atomic `replace_test_cases(question_id, test_cases)`.
