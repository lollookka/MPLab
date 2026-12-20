# `question_storage.py` — Interface for Group 4 Developers

**Owner:** Liang Bohao  
**Used by:** `question_service.py` (Keertti), `question_queries.py` (Sanchay)  
**Status:** Phase 1 (storage). Validation (`question_validation.py`) is Phase 2.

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

`max_mark` (agreed with Group 5) is the question's maximum mark, a positive integer, returned in the grading response. Storage stores it as given and does not validate it; validation will require it later.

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
| `create_question(title, description, language, test_cases=None, max_mark=None)` | `title: str`, `description: str`, `language: str`, `test_cases: list[dict] \| None` (each with `stdin`, `expected_stdout`, `is_hidden`, `sort_order`), `max_mark: int \| None` | Question dict **with** `test_cases`. New questions default to `is_archived=False`. Atomic: if any test case fails, nothing is saved | `StorageError` |
| `get_question(question_id, include_test_cases=False, include_hidden=False)` | `question_id: int`, `include_test_cases: bool`, `include_hidden: bool` (filters hidden test cases out of the list) | Question dict, including archived questions. `test_cases` included only if `include_test_cases=True` | `QuestionNotFoundError`, `StorageError` |
| `list_questions(include_archived=False)` | `include_archived: bool` | `list[question dict]` ordered by `id`, without test cases. Excludes archived questions by default; includes them when `True`. `[]` if none | `StorageError` |
| `update_question(question_id, *, title=None, description=None, language=None, max_mark=None)` | Keyword-only; `None` = leave unchanged | Updated question dict (no `test_cases`). ID never changes, test cases are **not** touched, `updated_at` refreshed | `QuestionNotFoundError`, `StorageError` |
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
- **Replacing all test cases of a question on `PUT`:** This is not a single storage call yet. Tell Liang if you need an atomic `replace_test_cases(question_id, test_cases)`.
