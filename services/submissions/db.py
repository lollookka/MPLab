"""SQLite persistence for Student Submissions and Results (Group 6).

This module only stores and retrieves data. It does not call Group 5 and it
does not speak HTTP; ``server.py`` and ``assessor.py`` build on top of it.

Shared database
---------------
The whole platform uses ONE SQLite file. ``SubmissionStore(db_path)`` picks
the path in this order (same rule as Group 4's ``QuestionStorage``):

1. the ``db_path`` argument,
2. the ``MPLAB_DB`` environment variable (the shared MPLab database file),
3. ``services/lecturer/lecturer_questions.db`` (Group 4's default file, so
   both services see the same ``Questions`` table during local development).

Group 6 only writes to its own tables (``submissions`` and
``submission_results``). The ``Questions`` table belongs to Group 4 and is
only READ here.

Rules enforced here
-------------------
* ``create_submission`` checks that the question exists and is not archived
  (and that the language matches) BEFORE anything is saved.
* Every connection runs ``PRAGMA foreign_keys = ON`` (SQLite default is off)
  and waits up to ``BUSY_TIMEOUT_SECONDS`` when another service holds a lock.
* ``attempt_number`` is assigned inside a ``BEGIN IMMEDIATE`` transaction so
  two simultaneous submissions can never get the same number.
* Student views never expose hidden test details (see ``mask_result``).

Errors
------
Every public method returns a value or raises a ``SubmissionError`` subclass;
raw ``sqlite3`` exceptions never leak out. Suggested HTTP mapping:
``ValidationError`` -> 400, ``NotFoundError`` -> 404,
``QuestionArchivedError`` -> 409, ``StorageError`` -> 500.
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
    "DEFAULT_DB_PATH",
    "SCHEMA_PATH",
    "SUPPORTED_LANGUAGES",
    "SubmissionError",
    "ValidationError",
    "NotFoundError",
    "QuestionNotFoundError",
    "SubmissionNotFoundError",
    "QuestionArchivedError",
    "StorageError",
    "mask_result",
    "SubmissionStore",
]

DB_PATH_ENV_VAR = "MPLAB_DB"
DEFAULT_DB_PATH = str(
    Path(__file__).resolve().parents[1] / "lecturer" / "lecturer_questions.db"
)
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
BUSY_TIMEOUT_SECONDS = 10

# API_SPEC.md section 4 (keep in sync with the CHECK in schema.sql).
SUPPORTED_LANGUAGES = (
    "c", "cpp", "java", "python", "javascript",
    "go", "ruby", "php", "haskell", "prolog",
)
_OVERALL_STATUSES = ("not_tested", "graded", "compile_error")
_ROLES = ("student", "lecturer")

# Result fields a student must never see for a hidden test case.
_HIDDEN_FIELDS = ("stdin", "expected_stdout", "actual_stdout", "stderr")

_RESULT_COLUMNS = (
    "test_case_id, test_index, passed, execute_status, exit_code, "
    "execution_time_ms, visible_to_student, stdin, expected_stdout, "
    "actual_stdout, stderr, message"
)


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------
class SubmissionError(Exception):
    """Base class for every error raised by this module."""


class ValidationError(SubmissionError):
    """The caller supplied invalid data (HTTP 400)."""


class NotFoundError(SubmissionError):
    """Base class for 'does not exist' errors (HTTP 404)."""


class QuestionNotFoundError(NotFoundError):
    """The question_id does not exist in the Questions table."""


class SubmissionNotFoundError(NotFoundError):
    """The submission id does not exist."""


class QuestionArchivedError(SubmissionError):
    """The question is archived; new submissions are rejected (HTTP 409)."""


class StorageError(SubmissionError):
    """Any other database failure. The sqlite3 error is in ``__cause__``."""


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def mask_result(result: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of one result with hidden-test details removed."""
    if result.get("visible_to_student"):
        return dict(result)
    return {k: v for k, v in result.items() if k not in _HIDDEN_FIELDS}


def _result_status(item: Any) -> Any:
    if not isinstance(item, dict):
        return None
    return item.get("execute_status", item.get("status"))


def _all_compile_errors(results: list[Any]) -> bool:
    """True if there is at least one result and all of them are compile errors."""
    return bool(results) and all(_result_status(r) == "compile_error" for r in results)


def _first_stderr(results: list[Any]) -> Optional[str]:
    """First non-empty ``stderr`` found in the results, else None."""
    for item in results:
        if isinstance(item, dict) and isinstance(item.get("stderr"), str) and item["stderr"]:
            return item["stderr"]
    return None


def _resolve_db_path(db_path: Optional[str]) -> str:
    return db_path or os.environ.get(DB_PATH_ENV_VAR) or DEFAULT_DB_PATH


# ---------------------------------------------------------------------------
# Store
# ---------------------------------------------------------------------------
class SubmissionStore:
    """All database access for Group 6.

    ``auto_init=True`` (default) creates the two Group 6 tables if they are
    missing (``CREATE TABLE IF NOT EXISTS``), so the service also works
    before the shared ``database/init_db.py`` has been run.
    """

    def __init__(self, db_path: Optional[str] = None, auto_init: bool = True):
        self.db_path = _resolve_db_path(db_path)
        if auto_init:
            self.init_schema()

    # -- connection handling ------------------------------------------------
    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        try:
            parent = Path(self.db_path).parent
            parent.mkdir(parents=True, exist_ok=True)
            # isolation_level=None -> autocommit; transactions are explicit.
            conn = sqlite3.connect(
                self.db_path, timeout=BUSY_TIMEOUT_SECONDS, isolation_level=None
            )
        except (sqlite3.Error, OSError) as exc:
            raise StorageError(f"Cannot open database {self.db_path!r}: {exc}") from exc
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_SECONDS * 1000}")
            yield conn
        except sqlite3.Error as exc:
            raise StorageError(f"Database error: {exc}") from exc
        finally:
            conn.close()

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Connection]:
        """BEGIN IMMEDIATE ... COMMIT, ROLLBACK on any exception."""
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                try:
                    conn.execute("ROLLBACK")
                except sqlite3.Error:
                    pass  # SQLite already rolled back; keep the original error
                raise
            else:
                conn.execute("COMMIT")

    def init_schema(self) -> None:
        """Create the Group 6 tables and indexes (safe to call repeatedly)."""
        script = SCHEMA_PATH.read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(script)

    # -- question lookup (Group 4's table, read-only) -----------------------
    @staticmethod
    def _find_question(conn: sqlite3.Connection, question_id: int) -> Optional[sqlite3.Row]:
        try:
            return conn.execute(
                "SELECT id, language, max_mark, is_archived FROM Questions WHERE id = ?",
                (question_id,),
            ).fetchone()
        except sqlite3.OperationalError as exc:
            if "no such table" in str(exc).lower():
                return None  # Group 4's table not created yet -> no questions
            raise

    # -- create -------------------------------------------------------------
    def create_submission(
        self, student_id: Any, question_id: Any, language: Any, source_code: Any
    ) -> dict[str, Any]:
        """Save a new attempt with ``overall_status = 'not_tested'``.

        Raises ValidationError, QuestionNotFoundError or QuestionArchivedError
        before anything is written.
        """
        if not isinstance(student_id, str) or not student_id.strip():
            raise ValidationError("student_id must be a non-empty string")
        if not _is_int(question_id) or question_id <= 0:
            raise ValidationError("question_id must be a positive integer")
        if language not in SUPPORTED_LANGUAGES:
            raise ValidationError(
                "language must be one of: " + ", ".join(SUPPORTED_LANGUAGES)
            )
        if not isinstance(source_code, str) or not source_code.strip():
            raise ValidationError("source_code must be a non-empty string")
        student_id = student_id.strip()

        with self._transaction() as conn:
            question = self._find_question(conn, question_id)
            if question is None:
                raise QuestionNotFoundError(f"Question {question_id} does not exist")
            if question["is_archived"]:
                raise QuestionArchivedError(
                    f"Question {question_id} is archived and no longer accepts submissions"
                )
            if str(question["language"]).lower() != language:
                raise ValidationError(
                    f"Question {question_id} requires language "
                    f"'{question['language']}', not '{language}'"
                )

            attempt = conn.execute(
                "SELECT COALESCE(MAX(attempt_number), 0) + 1 FROM submissions "
                "WHERE student_id = ? AND question_id = ?",
                (student_id, question_id),
            ).fetchone()[0]
            max_mark = question["max_mark"]
            if not _is_int(max_mark) or max_mark <= 0:
                max_mark = None
            cursor = conn.execute(
                "INSERT INTO submissions (student_id, question_id, attempt_number, "
                "language, source_code, overall_status, max_mark, submitted_at) "
                "VALUES (?, ?, ?, ?, ?, 'not_tested', ?, ?)",
                (student_id, question_id, attempt, language, source_code, max_mark, _now()),
            )
            new_id = cursor.lastrowid
        return self.get_submission(new_id, role="lecturer")

    # -- save Group 5's assessment -----------------------------------------
    def save_assessment(self, submission_id: int, assessment: dict[str, Any]) -> dict[str, Any]:
        """Store Group 5's result and replace all per-test rows.

        Also used for "Run tests again". Accepted keys (Group 6 contract):
        ``overall_status`` ('graded' or 'compile_error'), ``passed``,
        ``total``, ``max_mark``, ``score``, ``compile_stderr``, ``graded_at``
        and ``results`` (list). For each result, ``status`` is accepted as an
        alias of ``execute_status`` and ``is_hidden`` as the inverse of
        ``visible_to_student``, matching Group 5's current output.

        Group 5 does not return ``overall_status`` / ``compile_stderr`` yet.
        When ``overall_status`` is missing it is inferred: 'compile_error' if
        there is at least one result and every result's status is
        'compile_error', otherwise 'graded'. For a compile error with no
        ``compile_stderr``, the first non-empty result ``stderr`` is used.
        An explicit ``overall_status`` always wins.
        """
        if not isinstance(assessment, dict):
            raise ValidationError("assessment must be an object")
        results = assessment.get("results", [])
        if not isinstance(results, list):
            raise ValidationError("results must be a list")
        overall = assessment.get("overall_status")
        if overall is None:
            overall = "compile_error" if _all_compile_errors(results) else "graded"
        if overall not in ("graded", "compile_error"):
            raise ValidationError("overall_status must be 'graded' or 'compile_error'")
        compile_stderr = assessment.get("compile_stderr")
        if compile_stderr is None and overall == "compile_error":
            compile_stderr = _first_stderr(results)
        for key in ("passed", "total", "max_mark"):
            value = assessment.get(key)
            if value is not None and not _is_int(value):
                raise ValidationError(f"{key} must be an integer")
        score = assessment.get("score")
        if score is not None and not _is_number(score):
            raise ValidationError("score must be a number")

        rows = []
        for index, item in enumerate(results, start=1):
            if not isinstance(item, dict):
                raise ValidationError("each result must be an object")
            if "visible_to_student" in item:
                visible = bool(item["visible_to_student"])
            else:
                visible = not item.get("is_hidden", False)
            if "test_case_id" not in item or "passed" not in item:
                raise ValidationError("each result needs test_case_id and passed")
            rows.append((
                item["test_case_id"],
                item.get("test_index", index),
                int(bool(item["passed"])),
                item.get("execute_status", item.get("status")),
                item.get("exit_code"),
                item.get("execution_time_ms"),
                int(visible),
                item.get("stdin"),
                item.get("expected_stdout"),
                item.get("actual_stdout"),
                item.get("stderr"),
                item.get("message"),
            ))

        try:
            with self._transaction() as conn:
                self._require_submission(conn, submission_id)
                conn.execute(
                    "UPDATE submissions SET overall_status = ?, passed = ?, total = ?, "
                    "max_mark = COALESCE(?, max_mark), score = ?, compile_stderr = ?, "
                    "graded_at = ? WHERE id = ?",
                    (
                        overall, assessment.get("passed"), assessment.get("total"),
                        assessment.get("max_mark"), score,
                        compile_stderr,
                        assessment.get("graded_at") or _now(), submission_id,
                    ),
                )
                conn.execute(
                    "DELETE FROM submission_results WHERE submission_id = ?",
                    (submission_id,),
                )
                conn.executemany(
                    "INSERT INTO submission_results (submission_id, test_case_id, "
                    "test_index, passed, execute_status, exit_code, execution_time_ms, "
                    "visible_to_student, stdin, expected_stdout, actual_stdout, stderr, "
                    "message) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    [(submission_id, *row) for row in rows],
                )
        except StorageError as exc:
            # A CHECK / UNIQUE violation means the caller sent bad data.
            if isinstance(exc.__cause__, sqlite3.IntegrityError):
                raise ValidationError(f"Invalid assessment data: {exc.__cause__}") from exc
            raise
        return self.get_submission(submission_id, role="lecturer")

    # -- read ---------------------------------------------------------------
    @staticmethod
    def _require_submission(conn: sqlite3.Connection, submission_id: int) -> sqlite3.Row:
        row = conn.execute(
            "SELECT * FROM submissions WHERE id = ?", (submission_id,)
        ).fetchone()
        if row is None:
            raise SubmissionNotFoundError(f"Submission {submission_id} does not exist")
        return row

    @staticmethod
    def _load_results(conn: sqlite3.Connection, submission_id: int, role: str) -> list[dict[str, Any]]:
        rows = conn.execute(
            f"SELECT {_RESULT_COLUMNS} FROM submission_results "
            "WHERE submission_id = ? ORDER BY test_index",
            (submission_id,),
        ).fetchall()
        results = []
        for row in rows:
            item = dict(row)
            item["passed"] = bool(item["passed"])
            item["visible_to_student"] = bool(item["visible_to_student"])
            results.append(item if role == "lecturer" else mask_result(item))
        return results

    def get_submission(
        self, submission_id: int, role: str = "student", include_results: bool = True
    ) -> dict[str, Any]:
        """Return one submission. ``role='student'`` masks hidden tests."""
        if role not in _ROLES:
            raise ValidationError("role must be 'student' or 'lecturer'")
        with self._connect() as conn:
            submission = dict(self._require_submission(conn, submission_id))
            if include_results:
                submission["results"] = self._load_results(conn, submission_id, role)
        return submission

    def list_submissions(
        self,
        student_id: Optional[str] = None,
        question_id: Optional[int] = None,
        status: Optional[str] = None,
        latest_only: bool = False,
        include_results: bool = False,
        role: str = "student",
    ) -> list[dict[str, Any]]:
        """List submissions, newest first. ``status`` filters ``overall_status``."""
        if role not in _ROLES:
            raise ValidationError("role must be 'student' or 'lecturer'")
        if status is not None and status not in _OVERALL_STATUSES:
            raise ValidationError("status must be one of: " + ", ".join(_OVERALL_STATUSES))
        where, params = [], []
        if student_id is not None:
            where.append("s.student_id = ?")
            params.append(student_id)
        if question_id is not None:
            where.append("s.question_id = ?")
            params.append(question_id)
        if status is not None:
            where.append("s.overall_status = ?")
            params.append(status)
        if latest_only:
            where.append(
                "s.attempt_number = (SELECT MAX(attempt_number) FROM submissions x "
                "WHERE x.student_id = s.student_id AND x.question_id = s.question_id)"
            )
        sql = "SELECT s.* FROM submissions s"
        if where:
            sql += " WHERE " + " AND ".join(where)
        sql += " ORDER BY s.submitted_at DESC, s.id DESC"
        with self._connect() as conn:
            items = [dict(r) for r in conn.execute(sql, params).fetchall()]
            if include_results:
                for item in items:
                    item["results"] = self._load_results(conn, item["id"], role)
        return items

    # -- lecturer feedback --------------------------------------------------
    def save_feedback(self, submission_id: int, mark: Any, feedback: Any = None) -> dict[str, Any]:
        """Save the lecturer's ``mark`` and ``feedback``; set review_status.

        Requires ``0 <= mark <= max_mark``. ``max_mark`` comes from the
        submission, else from the question; if neither is known the request
        is rejected, because the upper bound cannot be checked.
        """
        if not _is_number(mark) or mark < 0:
            raise ValidationError("mark must be a number >= 0")
        if feedback is not None and not isinstance(feedback, str):
            raise ValidationError("feedback must be a string or null")

        with self._transaction() as conn:
            submission = self._require_submission(conn, submission_id)
            max_mark = submission["max_mark"]
            if max_mark is None:
                question = self._find_question(conn, submission["question_id"])
                if question is not None and _is_int(question["max_mark"]):
                    max_mark = question["max_mark"]
            if max_mark is None:
                raise ValidationError(
                    "max_mark is unknown for this submission, so mark cannot be validated"
                )
            if mark > max_mark:
                raise ValidationError(f"mark must be <= max_mark ({max_mark})")
            conn.execute(
                "UPDATE submissions SET mark = ?, feedback = ?, "
                "review_status = 'reviewed', reviewed_at = ? WHERE id = ?",
                (float(mark), feedback, _now(), submission_id),
            )
        return self.get_submission(submission_id, role="lecturer")
