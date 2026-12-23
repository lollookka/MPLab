"""SQLite persistence for Lecturer Question Management (Group 4).

This module only stores and retrieves data. It does NOT validate input
(titles, supported languages, sort_order values, ...). Validation belongs in
``question_validation.py`` and must run before calling this module. The only
checks done here are the ones the database itself enforces (NOT NULL columns
and the foreign key from ``Test_Cases.question_id`` to ``Questions.id``) plus
"does this ID exist" lookups.

Schema (README Section 7)
-------------------------
Questions(id, title, description, language, max_mark, is_archived,
          created_at, updated_at)
Test_Cases(id, question_id -> Questions.id, stdin, expected_stdout,
           is_hidden, sort_order)

Both ``id`` columns are AUTOINCREMENT, so the ID of a deleted question or
test case is never given out again (e.g. after ``update_question`` replaces
all test cases, the new ones get new IDs). This applies to databases created
with this schema; SQLite cannot add AUTOINCREMENT to an existing table, so an
older database file keeps reusing test-case IDs until it is recreated.

Databases created before ``is_archived`` existed are migrated automatically
when a QuestionStorage is created (see ``_migrate``): the column is added,
every existing question becomes active (``is_archived = False``), and
question IDs and test cases are left untouched. The same applies to
``max_mark`` (agreed with Group 5): databases without it get a nullable
column, and existing questions get ``max_mark = None``.

``max_mark`` is stored as given; requiring a positive integer is the
validation layer's job.

Archiving (README Section 3.3, archive-first policy agreed with Group 6)
-------------------------------------------------------------------------
``archive_question`` / ``unarchive_question`` only flip ``is_archived``.
An archived question keeps its ID and test cases, is still returned by
``get_question``, and is left out of ``list_questions`` unless
``include_archived=True``. Rejecting new submissions for archived questions
is the submission service's job (Group 6), not this module's.

Database location
-----------------
``QuestionStorage(db_path)`` uses, in order of priority:

1. the ``db_path`` argument,
2. the ``MPLAB_DB`` environment variable (the shared MPLab database file),
3. the ``MPLAB_LECTURER_DB`` environment variable (legacy name),
4. ``services/lecturer/lecturer_questions.db`` (DEFAULT_DB_PATH).

``":memory:"`` is supported (one in-memory database per QuestionStorage
instance), which is convenient for tests.

Errors
------
Every public method either returns a value or raises a ``StorageError``
subclass; raw ``sqlite3`` exceptions never leak out.

* ``QuestionNotFoundError``  -- unknown question ID.
* ``TestCaseNotFoundError``  -- unknown test-case ID.
* ``StorageError``           -- any other database failure (cannot open the
  file, NOT NULL / foreign-key violation, corrupt database, ...). The
  original ``sqlite3`` exception is available as ``__cause__``.

Both "not found" errors subclass ``NotFoundError`` so callers can map them to
HTTP 404 with a single ``except NotFoundError``.

Permanent deletion (policy NOT YET AGREED -- see delete_question)
-----------------------------------------------------------------
Use archiving for questions that are no longer offered. ``delete_question``
removes the question for good and CASCADE-deletes its test cases; it does
not (and cannot) check whether Group 6 submissions still reference the
question. The cascade choice is made in exactly one place:
``_TEST_CASES_FK_ON_DELETE``.
"""

from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Optional

__all__ = [
    "DB_PATH_ENV_VAR",
    "LEGACY_DB_PATH_ENV_VAR",
    "DEFAULT_DB_PATH",
    "StorageError",
    "NotFoundError",
    "QuestionNotFoundError",
    "TestCaseNotFoundError",
    "QuestionStorage",
]

DB_PATH_ENV_VAR = "MPLAB_DB"
LEGACY_DB_PATH_ENV_VAR = "MPLAB_LECTURER_DB"
DEFAULT_DB_PATH = str(Path(__file__).resolve().parent / "lecturer_questions.db")

# ---------------------------------------------------------------------------
# DELETION POLICY -- change here once the team has agreed.
#   "CASCADE"  : deleting a question also deletes its test cases (current).
#   "RESTRICT" : a question that still has test cases cannot be deleted
#                (delete_question would then raise StorageError).
# NOTE: this only affects databases created after the change. SQLite cannot
# ALTER a foreign key, so an existing database file must be recreated.
# ---------------------------------------------------------------------------
_TEST_CASES_FK_ON_DELETE = "CASCADE"

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS Questions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    language    TEXT NOT NULL,
    max_mark    INTEGER,
    is_archived BOOLEAN NOT NULL DEFAULT 0,
    created_at  TIMESTAMP,
    updated_at  TIMESTAMP
);

CREATE TABLE IF NOT EXISTS Test_Cases (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    question_id     INTEGER NOT NULL
                    REFERENCES Questions(id) ON DELETE {_TEST_CASES_FK_ON_DELETE},
    stdin           TEXT NOT NULL,
    expected_stdout TEXT NOT NULL,
    is_hidden       BOOLEAN NOT NULL,
    sort_order      INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_test_cases_question_order
    ON Test_Cases (question_id, sort_order);
"""

# Migration for databases created before is_archived was added. Existing rows
# get the DEFAULT, i.e. 0 (active). Keep in sync with the CREATE TABLE above.
_ADD_IS_ARCHIVED = (
    "ALTER TABLE Questions ADD COLUMN is_archived BOOLEAN NOT NULL DEFAULT 0"
)
# Migration for databases created before max_mark was added. Existing rows
# get NULL. Keep in sync with the CREATE TABLE above.
_ADD_MAX_MARK = "ALTER TABLE Questions ADD COLUMN max_mark INTEGER"

_QUESTION_COLUMNS = (
    "id, title, description, language, max_mark, is_archived, created_at, updated_at"
)
_TEST_CASE_COLUMNS = "id, question_id, stdin, expected_stdout, is_hidden, sort_order"


# ---------------------------------------------------------------------------
# Exceptions
# ---------------------------------------------------------------------------
class StorageError(Exception):
    """Any failure in the storage layer (wraps sqlite3 errors)."""


class NotFoundError(StorageError):
    """Base class for "the requested record does not exist"."""


class QuestionNotFoundError(NotFoundError):
    def __init__(self, question_id: int):
        self.question_id = question_id
        super().__init__(f"Question {question_id} not found")


class TestCaseNotFoundError(NotFoundError):
    __test__ = False  # stop pytest from trying to collect this class

    def __init__(self, test_case_id: int):
        self.test_case_id = test_case_id
        super().__init__(f"Test case {test_case_id} not found")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _now() -> str:
    """Current UTC time as an ISO 8601 string, e.g. '2026-12-05T13:45:00+00:00'."""
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _question_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    question = {key: row[key] for key in row.keys()}
    question["is_archived"] = bool(question["is_archived"])
    return question


def _test_case_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    tc = {key: row[key] for key in row.keys()}
    tc["is_hidden"] = bool(tc["is_hidden"])
    return tc


def _hidden_to_db(value: Any) -> Any:
    # Store booleans as 0/1. None is passed through so the NOT NULL
    # constraint reports it; anything else is stored as given (validation
    # is Phase 2's job).
    return int(value) if isinstance(value, bool) else value


# ---------------------------------------------------------------------------
# Storage
# ---------------------------------------------------------------------------
class QuestionStorage:
    """CRUD access to the Questions and Test_Cases tables.

    Creating an instance initialises the database (tables are created if they
    do not exist), so it is ready to use immediately::

        storage = QuestionStorage()                 # env var or default file
        storage = QuestionStorage("/tmp/test.db")   # explicit file
        storage = QuestionStorage(":memory:")       # throwaway, for tests

    For a file database each call opens and closes its own connection, so an
    instance can be shared between threads/requests.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = str(
            db_path
            or os.environ.get(DB_PATH_ENV_VAR)
            or os.environ.get(LEGACY_DB_PATH_ENV_VAR)
            or DEFAULT_DB_PATH
        )
        # ":memory:" databases vanish when their connection closes, so keep one.
        self._memory_conn: Optional[sqlite3.Connection] = None
        self.init_db()

    # -- connection handling ------------------------------------------------
    def _open(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        # Must be set on every connection; SQLite defaults it to OFF.
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """Yield a connection inside a transaction.

        Commits on success, rolls back on any exception, and converts
        sqlite3 errors into StorageError. So are OverflowError (an integer
        too large for SQLite, e.g. ``max_mark=2**63``) and UnicodeEncodeError
        (text SQLite cannot store, e.g. a lone surrogate such as "\\ud800").
        Our own StorageError subclasses (e.g. QuestionNotFoundError) pass
        through unchanged.
        """
        conn = None
        try:
            if self.db_path == ":memory:":
                if self._memory_conn is None:
                    self._memory_conn = self._open()
                conn = self._memory_conn
            else:
                conn = self._open()
            with conn:  # commit / rollback
                yield conn
        except (sqlite3.Error, OverflowError, UnicodeEncodeError) as exc:
            raise StorageError(f"Database error: {exc}") from exc
        finally:
            if conn is not None and conn is not self._memory_conn:
                conn.close()

    def close(self) -> None:
        """Close the kept connection of a ":memory:" database (no-op otherwise)."""
        if self._memory_conn is not None:
            self._memory_conn.close()
            self._memory_conn = None

    def init_db(self) -> None:
        """Create the tables and index if they do not exist, then migrate.

        Safe to run any number of times, on a new or an existing database.
        """
        with self._transaction() as conn:
            conn.executescript(_SCHEMA)
            self._migrate(conn)

    @staticmethod
    def _migrate(conn: sqlite3.Connection) -> None:
        """Bring an older database up to the current schema.

        Adds ``Questions.is_archived`` (default 0 = active) and
        ``Questions.max_mark`` (NULL) if they are missing. ALTER TABLE ...
        ADD COLUMN keeps every existing row, ID and the AUTOINCREMENT
        counter, and does not touch Test_Cases.

        BEGIN IMMEDIATE takes the write lock before checking, so two
        processes starting at once cannot both try to add a column.
        """
        conn.execute("BEGIN IMMEDIATE")
        columns = {row["name"] for row in conn.execute("PRAGMA table_info(Questions)")}
        if "is_archived" not in columns:
            conn.execute(_ADD_IS_ARCHIVED)
        if "max_mark" not in columns:
            conn.execute(_ADD_MAX_MARK)

    # -- internal lookups ---------------------------------------------------
    @staticmethod
    def _fetch_question(conn: sqlite3.Connection, question_id: int) -> dict[str, Any]:
        row = conn.execute(
            f"SELECT {_QUESTION_COLUMNS} FROM Questions WHERE id = ?", (question_id,)
        ).fetchone()
        if row is None:
            raise QuestionNotFoundError(question_id)
        return _question_row_to_dict(row)

    @staticmethod
    def _fetch_test_case(conn: sqlite3.Connection, test_case_id: int) -> dict[str, Any]:
        row = conn.execute(
            f"SELECT {_TEST_CASE_COLUMNS} FROM Test_Cases WHERE id = ?", (test_case_id,)
        ).fetchone()
        if row is None:
            raise TestCaseNotFoundError(test_case_id)
        return _test_case_row_to_dict(row)

    @staticmethod
    def _fetch_test_cases(
        conn: sqlite3.Connection, question_id: int, include_hidden: bool
    ) -> list[dict[str, Any]]:
        sql = f"SELECT {_TEST_CASE_COLUMNS} FROM Test_Cases WHERE question_id = ?"
        if not include_hidden:
            sql += " AND is_hidden = 0"
        # id breaks ties between equal sort_order values so order is deterministic.
        sql += " ORDER BY sort_order, id"
        return [_test_case_row_to_dict(r) for r in conn.execute(sql, (question_id,))]

    @staticmethod
    def _insert_test_case(
        conn: sqlite3.Connection, question_id: int, test_case: dict[str, Any]
    ) -> int:
        cur = conn.execute(
            "INSERT INTO Test_Cases (question_id, stdin, expected_stdout, is_hidden, sort_order) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                question_id,
                test_case.get("stdin"),
                test_case.get("expected_stdout"),
                _hidden_to_db(test_case.get("is_hidden")),
                test_case.get("sort_order"),
            ),
        )
        return cur.lastrowid

    # -- questions ----------------------------------------------------------
    def create_question(
        self,
        title: str,
        description: str,
        language: str,
        test_cases: Optional[list[dict[str, Any]]] = None,
        max_mark: Optional[int] = None,
    ) -> dict[str, Any]:
        """Insert a question (and optionally its test cases) atomically.

        ``test_cases`` items are dicts with keys stdin, expected_stdout,
        is_hidden, sort_order. If any insert fails, nothing is stored.

        New questions are active (``is_archived`` False). ``max_mark`` is
        stored as given (None if omitted).
        Returns the stored question dict including ``test_cases`` (ordered).
        """
        now = _now()
        with self._transaction() as conn:
            cur = conn.execute(
                "INSERT INTO Questions "
                "(title, description, language, max_mark, created_at, updated_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (title, description, language, max_mark, now, now),
            )
            question_id = cur.lastrowid
            for tc in test_cases or []:
                self._insert_test_case(conn, question_id, tc)
            question = self._fetch_question(conn, question_id)
            question["test_cases"] = self._fetch_test_cases(conn, question_id, True)
            return question

    def get_question(
        self,
        question_id: int,
        include_test_cases: bool = False,
        include_hidden: bool = False,
    ) -> dict[str, Any]:
        """Return one question, whether it is active or archived.

        With ``include_test_cases=True`` the dict gets a ``test_cases`` list
        (ordered by sort_order); hidden test cases are omitted unless
        ``include_hidden=True``.

        Raises QuestionNotFoundError if the ID does not exist.
        """
        with self._transaction() as conn:
            question = self._fetch_question(conn, question_id)
            if include_test_cases:
                question["test_cases"] = self._fetch_test_cases(
                    conn, question_id, include_hidden
                )
            return question

    def list_questions(self, include_archived: bool = False) -> list[dict[str, Any]]:
        """Return questions ordered by id (without test cases).

        Archived questions are left out unless ``include_archived=True``.
        """
        sql = f"SELECT {_QUESTION_COLUMNS} FROM Questions"
        if not include_archived:
            sql += " WHERE is_archived = 0"
        sql += " ORDER BY id"
        with self._transaction() as conn:
            return [_question_row_to_dict(r) for r in conn.execute(sql)]

    def update_question(
        self,
        question_id: int,
        *,
        title: Optional[str] = None,
        description: Optional[str] = None,
        language: Optional[str] = None,
        max_mark: Optional[int] = None,
        test_cases: Optional[list[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Update the given fields of a question; ``None`` means "leave unchanged".

        The question ID never changes. ``updated_at`` is refreshed on every call.

        ``test_cases`` is optional and keyword-only, like the other fields:
        - omitted or ``None``: the question's existing test cases are left
          unchanged;
        - a list of test-case dicts (same keys as in ``create_question``:
          stdin, expected_stdout, is_hidden, sort_order): all existing test
          cases of the question are replaced by this list. The replacement
          runs in the same transaction as the detail update, so if any part
          fails, both the question details and the old test cases stay
          unchanged. The new test cases get new IDs.

        Storage does not validate ``test_cases`` (e.g. it does not require at
        least one test case); validate before calling.

        Returns the updated question dict (without test cases).
        Raises QuestionNotFoundError if the ID does not exist.
        """
        changes = {
            k: v
            for k, v in (
                ("title", title),
                ("description", description),
                ("language", language),
                ("max_mark", max_mark),
            )
            if v is not None
        }
        changes["updated_at"] = _now()
        assignments = ", ".join(f"{column} = ?" for column in changes)
        with self._transaction() as conn:
            cur = conn.execute(
                f"UPDATE Questions SET {assignments} WHERE id = ?",
                (*changes.values(), question_id),
            )
            if cur.rowcount == 0:
                raise QuestionNotFoundError(question_id)
            if test_cases is not None:
                conn.execute(
                    "DELETE FROM Test_Cases WHERE question_id = ?", (question_id,)
                )
                for tc in test_cases:
                    self._insert_test_case(conn, question_id, tc)
            return self._fetch_question(conn, question_id)

    def archive_question(self, question_id: int) -> dict[str, Any]:
        """Mark a question as archived (no longer offered for new submissions).

        The question keeps its ID and test cases and stays retrievable with
        ``get_question``. Archiving an already archived question is a no-op.
        ``updated_at`` is refreshed only when the status actually changes.

        Returns the question dict (without test cases).
        Raises QuestionNotFoundError if the ID does not exist.
        """
        return self._set_archived(question_id, True)

    def unarchive_question(self, question_id: int) -> dict[str, Any]:
        """Make an archived question active again. Same rules as archive_question."""
        return self._set_archived(question_id, False)

    def _set_archived(self, question_id: int, archived: bool) -> dict[str, Any]:
        with self._transaction() as conn:
            conn.execute(
                "UPDATE Questions SET is_archived = ?, updated_at = ? "
                "WHERE id = ? AND is_archived != ?",
                (int(archived), _now(), question_id, int(archived)),
            )
            # No row changed: either it was already in that state, or the ID
            # does not exist -- _fetch_question raises in the second case.
            return self._fetch_question(conn, question_id)

    def delete_question(self, question_id: int) -> None:
        """Permanently delete a question and its test cases.

        Prefer ``archive_question``. Permanent deletion must only be used once
        no submissions reference the question; this layer cannot check that,
        so the caller (with Group 6) must. The final permanent-deletion policy
        is not yet agreed.

        Test cases are CASCADE-deleted with the question. To change this,
        edit ``_TEST_CASES_FK_ON_DELETE`` at the top of this module.

        Raises QuestionNotFoundError if the ID does not exist.
        """
        with self._transaction() as conn:
            cur = conn.execute("DELETE FROM Questions WHERE id = ?", (question_id,))
            if cur.rowcount == 0:
                raise QuestionNotFoundError(question_id)

    # -- test cases ---------------------------------------------------------
    def add_test_case(
        self,
        question_id: int,
        stdin: str,
        expected_stdout: str,
        is_hidden: bool,
        sort_order: int,
    ) -> dict[str, Any]:
        """Add a test case to an existing question.

        Returns the stored test-case dict.
        Raises QuestionNotFoundError if the question does not exist.
        """
        with self._transaction() as conn:
            self._fetch_question(conn, question_id)  # clear error instead of FK failure
            test_case_id = self._insert_test_case(
                conn,
                question_id,
                {
                    "stdin": stdin,
                    "expected_stdout": expected_stdout,
                    "is_hidden": is_hidden,
                    "sort_order": sort_order,
                },
            )
            return self._fetch_test_case(conn, test_case_id)

    def get_test_case(self, test_case_id: int) -> dict[str, Any]:
        """Return one test case. Raises TestCaseNotFoundError if unknown."""
        with self._transaction() as conn:
            return self._fetch_test_case(conn, test_case_id)

    def list_test_cases(
        self, question_id: int, include_hidden: bool = False
    ) -> list[dict[str, Any]]:
        """Return a question's test cases ordered by sort_order (then id).

        Hidden test cases are omitted unless ``include_hidden=True``.
        Raises QuestionNotFoundError if the question does not exist (an
        existing question with no test cases returns ``[]``).
        """
        with self._transaction() as conn:
            self._fetch_question(conn, question_id)
            return self._fetch_test_cases(conn, question_id, include_hidden)

    def update_test_case(
        self,
        test_case_id: int,
        *,
        stdin: Optional[str] = None,
        expected_stdout: Optional[str] = None,
        is_hidden: Optional[bool] = None,
        sort_order: Optional[int] = None,
    ) -> dict[str, Any]:
        """Update the given fields of a test case; ``None`` means "leave unchanged".

        (An empty string is a real value, e.g. ``stdin=""`` clears the input.)
        A test case cannot be moved to another question.

        Returns the updated test-case dict.
        Raises TestCaseNotFoundError if the ID does not exist.
        """
        changes = {
            k: v
            for k, v in (
                ("stdin", stdin),
                ("expected_stdout", expected_stdout),
                ("is_hidden", _hidden_to_db(is_hidden)),
                ("sort_order", sort_order),
            )
            if v is not None
        }
        with self._transaction() as conn:
            if changes:
                assignments = ", ".join(f"{column} = ?" for column in changes)
                cur = conn.execute(
                    f"UPDATE Test_Cases SET {assignments} WHERE id = ?",
                    (*changes.values(), test_case_id),
                )
                if cur.rowcount == 0:
                    raise TestCaseNotFoundError(test_case_id)
            return self._fetch_test_case(conn, test_case_id)

    def delete_test_case(self, test_case_id: int) -> None:
        """Delete one test case. Raises TestCaseNotFoundError if unknown."""
        with self._transaction() as conn:
            cur = conn.execute("DELETE FROM Test_Cases WHERE id = ?", (test_case_id,))
            if cur.rowcount == 0:
                raise TestCaseNotFoundError(test_case_id)
