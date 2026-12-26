"""Unit tests for services/submissions/db.py (stdlib unittest).

Run from the repository root:

    py -m unittest services.submissions.test_submissions -v

Group 4's real ``QuestionStorage`` creates the ``Questions`` table, so these
tests also catch drift between the two groups' use of the shared database.
"""

import os
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from services.lecturer.question_storage import QuestionStorage  # noqa: E402
from services.submissions import db  # noqa: E402
from services.submissions.db import (  # noqa: E402
    QuestionArchivedError,
    QuestionNotFoundError,
    SubmissionNotFoundError,
    SubmissionStore,
    ValidationError,
)

GO_CODE = 'package main\nimport "fmt"\nfunc main() { fmt.Println(1) }\n'


def _assessment(**overrides):
    data = {
        "overall_status": "graded",
        "passed": 1,
        "total": 2,
        "max_mark": 10,
        "score": 5.0,
        "compile_stderr": None,
        "graded_at": "2026-12-25T10:00:00Z",
        "results": [
            {
                "test_case_id": 1, "test_index": 1, "passed": True,
                "execute_status": "success", "exit_code": 0,
                "execution_time_ms": 10, "visible_to_student": True,
                "stdin": "1\n", "expected_stdout": "1\n",
                "actual_stdout": "1\n", "stderr": "", "message": None,
            },
            {
                "test_case_id": 2, "test_index": 2, "passed": False,
                "execute_status": "success", "exit_code": 0,
                "execution_time_ms": 12, "visible_to_student": False,
                "stdin": "SECRET-IN", "expected_stdout": "SECRET-OUT",
                "actual_stdout": "wrong", "stderr": "SECRET-ERR",
                "message": "Output did not match expected result.",
            },
        ],
    }
    data.update(overrides)
    return data


class SubmissionTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.path = os.path.join(self._tmp.name, "mplab.db")
        self.questions = QuestionStorage(self.path)
        q = self.questions.create_question("Sum", "Add numbers", "go", max_mark=10)
        self.qid = q["id"]
        self.store = SubmissionStore(self.path)

    def make(self, student="22000741"):
        return self.store.create_submission(student, self.qid, "go", GO_CODE)


class DatabasePathTests(unittest.TestCase):
    def test_argument_beats_env_and_default(self):
        old = os.environ.get(db.DB_PATH_ENV_VAR)
        os.environ[db.DB_PATH_ENV_VAR] = "from_env.db"
        try:
            self.assertEqual(db._resolve_db_path("arg.db"), "arg.db")
            self.assertEqual(db._resolve_db_path(None), "from_env.db")
            del os.environ[db.DB_PATH_ENV_VAR]
            self.assertEqual(db._resolve_db_path(None), db.DEFAULT_DB_PATH)
        finally:
            if old is None:
                os.environ.pop(db.DB_PATH_ENV_VAR, None)
            else:
                os.environ[db.DB_PATH_ENV_VAR] = old

    def test_foreign_keys_pragma_is_on(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SubmissionStore(os.path.join(tmp, "x.db"))
            with store._connect() as conn:
                self.assertEqual(conn.execute("PRAGMA foreign_keys").fetchone()[0], 1)


class QuestionCheckTests(SubmissionTestCase):
    def test_saves_when_question_exists(self):
        sub = self.make()
        self.assertEqual(sub["overall_status"], "not_tested")
        self.assertEqual(sub["attempt_number"], 1)
        self.assertEqual(sub["max_mark"], 10)  # copied from the question

    def test_unknown_question_is_rejected_and_nothing_saved(self):
        with self.assertRaises(QuestionNotFoundError):
            self.store.create_submission("22000741", 999, "go", GO_CODE)
        self.assertEqual(self.store.list_submissions(), [])

    def test_archived_question_is_rejected(self):
        self.questions.archive_question(self.qid)
        with self.assertRaises(QuestionArchivedError):
            self.make()
        self.assertEqual(self.store.list_submissions(), [])

    def test_unarchived_question_accepts_again(self):
        self.questions.archive_question(self.qid)
        self.questions.unarchive_question(self.qid)
        self.assertEqual(self.make()["attempt_number"], 1)

    def test_language_must_match_question(self):
        with self.assertRaises(ValidationError):
            self.store.create_submission("22000741", self.qid, "python", "print(1)")

    def test_missing_questions_table_means_question_not_found(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = SubmissionStore(os.path.join(tmp, "empty.db"))
            with self.assertRaises(QuestionNotFoundError):
                store.create_submission("22000741", 1, "go", GO_CODE)

    def test_old_submissions_survive_archiving(self):
        sub = self.make()
        self.questions.archive_question(self.qid)
        self.assertEqual(self.store.get_submission(sub["id"])["question_id"], self.qid)


class ValidationTests(SubmissionTestCase):
    def test_bad_input(self):
        bad = [
            ("", self.qid, "go", GO_CODE),
            (None, self.qid, "go", GO_CODE),
            ("s", 0, "go", GO_CODE),
            ("s", "1", "go", GO_CODE),
            ("s", True, "go", GO_CODE),
            ("s", self.qid, "cobol", GO_CODE),
            ("s", self.qid, "go", "   "),
            ("s", self.qid, "go", None),
        ]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValidationError):
                self.store.create_submission(*args)


class AttemptNumberTests(SubmissionTestCase):
    def test_attempts_count_per_student_and_question(self):
        self.assertEqual([self.make()["attempt_number"] for _ in range(3)], [1, 2, 3])
        self.assertEqual(self.make("other")["attempt_number"], 1)
        q2 = self.questions.create_question("Other", "x", "go", max_mark=5)["id"]
        sub = self.store.create_submission("22000741", q2, "go", GO_CODE)
        self.assertEqual(sub["attempt_number"], 1)

    def test_latest_only(self):
        for _ in range(3):
            self.make()
        latest = self.store.list_submissions(latest_only=True)
        self.assertEqual([s["attempt_number"] for s in latest], [3])


class AssessmentTests(SubmissionTestCase):
    def test_save_and_replace_results(self):
        sub = self.make()
        saved = self.store.save_assessment(sub["id"], _assessment())
        self.assertEqual(saved["overall_status"], "graded")
        self.assertEqual(saved["score"], 5.0)
        self.assertEqual(len(saved["results"]), 2)
        # Retest: results are replaced, not appended.
        again = self.store.save_assessment(
            sub["id"], _assessment(passed=2, score=10.0, results=_assessment()["results"][:1])
        )
        self.assertEqual(len(again["results"]), 1)
        self.assertEqual(again["score"], 10.0)

    def test_group5_style_results_are_accepted(self):
        sub = self.make()
        saved = self.store.save_assessment(sub["id"], {
            "passed": 1, "total": 1, "max_mark": 10, "score": 10.0,
            "results": [{"test_case_id": 7, "passed": True,
                         "is_hidden": True, "status": "success"}],
        })
        result = saved["results"][0]
        self.assertEqual(result["execute_status"], "success")
        self.assertFalse(result["visible_to_student"])

    def test_compile_error(self):
        sub = self.make()
        saved = self.store.save_assessment(sub["id"], {
            "overall_status": "compile_error", "passed": 0, "total": 2,
            "score": 0, "compile_stderr": "syntax error", "results": [],
        })
        self.assertEqual(saved["overall_status"], "compile_error")
        self.assertEqual(saved["compile_stderr"], "syntax error")

    def test_compile_error_is_inferred_from_group5_output(self):
        # Group 5 sends no overall_status / compile_stderr: infer both.
        sub = self.make()
        saved = self.store.save_assessment(sub["id"], {
            "passed": 0, "total": 2, "max_mark": 10, "score": 0.0,
            "results": [
                {"test_case_id": 1, "passed": False, "is_hidden": False,
                 "status": "compile_error", "stderr": "main.go:3: syntax error"},
                {"test_case_id": 2, "passed": False, "is_hidden": True,
                 "status": "compile_error"},
            ],
        })
        self.assertEqual(saved["overall_status"], "compile_error")
        self.assertEqual(saved["compile_stderr"], "main.go:3: syntax error")
        self.assertEqual(
            [s["id"] for s in self.store.list_submissions(status="compile_error")],
            [sub["id"]],
        )

    def test_mixed_results_are_not_inferred_as_compile_error(self):
        sub = self.make()
        saved = self.store.save_assessment(sub["id"], {
            "passed": 0, "total": 2, "max_mark": 10, "score": 0.0,
            "results": [
                {"test_case_id": 1, "passed": False, "status": "compile_error"},
                {"test_case_id": 2, "passed": False, "status": "runtime_error"},
            ],
        })
        self.assertEqual(saved["overall_status"], "graded")
        self.assertIsNone(saved["compile_stderr"])

    def test_no_results_is_graded_and_explicit_status_wins(self):
        sub = self.make()
        self.assertEqual(
            self.store.save_assessment(sub["id"], {"passed": 0, "total": 1, "results": []})[
                "overall_status"], "graded")
        explicit = self.store.save_assessment(sub["id"], {
            "overall_status": "graded", "passed": 0, "total": 1,
            "results": [{"test_case_id": 1, "passed": False, "status": "compile_error",
                         "stderr": "boom"}],
        })
        self.assertEqual(explicit["overall_status"], "graded")

    def test_bad_assessment_is_rejected_and_old_data_kept(self):
        sub = self.make()
        self.store.save_assessment(sub["id"], _assessment())
        broken = _assessment(results=[
            {"test_case_id": 1, "passed": True, "execute_status": "nonsense",
             "visible_to_student": True},
        ])
        with self.assertRaises(ValidationError):
            self.store.save_assessment(sub["id"], broken)
        self.assertEqual(len(self.store.get_submission(sub["id"], "lecturer")["results"]), 2)

    def test_passed_cannot_exceed_total(self):
        sub = self.make()
        with self.assertRaises(ValidationError):
            self.store.save_assessment(sub["id"], _assessment(passed=3, total=2))

    def test_unknown_submission(self):
        with self.assertRaises(SubmissionNotFoundError):
            self.store.save_assessment(999, _assessment())


class MaskingTests(SubmissionTestCase):
    def test_student_never_sees_hidden_details(self):
        sub = self.make()
        self.store.save_assessment(sub["id"], _assessment())
        student = self.store.get_submission(sub["id"], role="student")
        hidden = student["results"][1]
        for field in ("stdin", "expected_stdout", "actual_stdout", "stderr"):
            self.assertNotIn(field, hidden)
        self.assertEqual(hidden["message"], "Output did not match expected result.")
        self.assertNotIn("SECRET", repr(student["results"]))
        self.assertEqual(student["results"][0]["expected_stdout"], "1\n")

    def test_lecturer_sees_everything(self):
        sub = self.make()
        self.store.save_assessment(sub["id"], _assessment())
        lecturer = self.store.get_submission(sub["id"], role="lecturer")
        self.assertEqual(lecturer["results"][1]["expected_stdout"], "SECRET-OUT")

    def test_list_masks_for_students(self):
        sub = self.make()
        self.store.save_assessment(sub["id"], _assessment())
        listed = self.store.list_submissions(include_results=True)
        self.assertNotIn("SECRET", repr(listed))

    def test_invalid_role(self):
        sub = self.make()
        with self.assertRaises(ValidationError):
            self.store.get_submission(sub["id"], role="admin")


class CascadeTests(SubmissionTestCase):
    def test_deleting_submission_deletes_results(self):
        sub = self.make()
        self.store.save_assessment(sub["id"], _assessment())
        with self.store._connect() as conn:
            conn.execute("DELETE FROM submissions WHERE id = ?", (sub["id"],))
            count = conn.execute("SELECT COUNT(*) FROM submission_results").fetchone()[0]
        self.assertEqual(count, 0)


class ListFilterTests(SubmissionTestCase):
    def test_filters(self):
        a, b = self.make("a"), self.make("b")
        self.store.save_assessment(a["id"], _assessment())
        self.assertEqual(len(self.store.list_submissions(student_id="a")), 1)
        self.assertEqual(len(self.store.list_submissions(question_id=self.qid)), 2)
        graded = self.store.list_submissions(status="graded")
        self.assertEqual([s["id"] for s in graded], [a["id"]])
        self.assertEqual([s["id"] for s in self.store.list_submissions(status="not_tested")], [b["id"]])
        with self.assertRaises(ValidationError):
            self.store.list_submissions(status="bogus")


class FeedbackTests(SubmissionTestCase):
    def test_valid_feedback_marks_reviewed(self):
        sub = self.make()
        saved = self.store.save_feedback(sub["id"], 7.5, "Good work")
        self.assertEqual(saved["mark"], 7.5)
        self.assertEqual(saved["feedback"], "Good work")
        self.assertEqual(saved["review_status"], "reviewed")
        self.assertIsNotNone(saved["reviewed_at"])

    def test_mark_above_max_mark_rejected(self):
        sub = self.make()
        with self.assertRaises(ValidationError):
            self.store.save_feedback(sub["id"], 10.5, "x")

    def test_invalid_marks_rejected(self):
        sub = self.make()
        for bad in (-1, "5", None, True):
            with self.subTest(mark=bad), self.assertRaises(ValidationError):
                self.store.save_feedback(sub["id"], bad, "x")

    def test_null_max_mark_falls_back_to_question(self):
        sub = self.make()
        with self.store._connect() as conn:
            conn.execute("UPDATE submissions SET max_mark = NULL WHERE id = ?", (sub["id"],))
        with self.assertRaises(ValidationError):
            self.store.save_feedback(sub["id"], 11, "x")
        self.assertEqual(self.store.save_feedback(sub["id"], 9, "x")["mark"], 9)

    def test_unknown_max_mark_rejected(self):
        nomark = self.questions.create_question("No mark", "x", "go")["id"]
        sub = self.store.create_submission("22000741", nomark, "go", GO_CODE)
        self.assertIsNone(sub["max_mark"])
        with self.assertRaises(ValidationError):
            self.store.save_feedback(sub["id"], 1, "x")

    def test_unknown_submission(self):
        with self.assertRaises(SubmissionNotFoundError):
            self.store.save_feedback(999, 1, "x")


if __name__ == "__main__":
    unittest.main()
