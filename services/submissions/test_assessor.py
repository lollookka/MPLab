import os
import sqlite3
import tempfile
import unittest

from services.submissions.assessor import assess_and_save
from services.submissions.db import SubmissionStore


class TestAssessorMockMode(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmpdir.name, "test.db")
        conn = sqlite3.connect(self.db_path)
        conn.execute(
            "CREATE TABLE Questions ("
            "id INTEGER PRIMARY KEY, language TEXT, max_mark INTEGER, is_archived INTEGER DEFAULT 0)"
        )
        conn.execute("INSERT INTO Questions VALUES (1, 'go', 10, 0)")
        conn.commit()
        conn.close()

        self.store = SubmissionStore(self.db_path)
        self.sub = self.store.create_submission("22000741", 1, "go", "package main")

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_mock_pass(self):
        saved = assess_and_save(self.store, self.sub["id"], mode="mock", mock_outcome="pass")
        self.assertEqual(saved["overall_status"], "graded")
        self.assertEqual(saved["score"], 10.0)
        self.assertEqual(saved["passed"], 2)

    def test_mock_fail_and_hidden_masking(self):
        saved = assess_and_save(self.store, self.sub["id"], mode="mock", mock_outcome="fail")
        self.assertEqual(saved["overall_status"], "graded")
        self.assertEqual(saved["score"], 5.0)

        student_view = self.store.get_submission(self.sub["id"], role="student")
        hidden_row = student_view["results"][1]
        self.assertNotIn("stdin", hidden_row)
        self.assertNotIn("actual_stdout", hidden_row)

    def test_mock_compile_error(self):
        saved = assess_and_save(
            self.store, self.sub["id"], mode="mock", mock_outcome="compile_error"
        )
        self.assertEqual(saved["overall_status"], "compile_error")
        self.assertEqual(saved["score"], 0.0)


if __name__ == "__main__":
    unittest.main()