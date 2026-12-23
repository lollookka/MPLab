"""Tests for Lecturer Question Management.

Storage layer (question_storage.py), covering the storage-related
cases in README Section 10. Validation tests (invalid data, unsupported
language, ...) are in test_question_validation.py.

Run from the repository root:  python -m pytest services/lecturer/tests
"""

import sqlite3

import pytest

from services.lecturer import question_storage as qs
from services.lecturer.question_storage import (
    NotFoundError,
    QuestionNotFoundError,
    QuestionStorage,
    StorageError,
    TestCaseNotFoundError,
)

UNKNOWN_ID = 9999


def make_question(storage, test_cases=None, **overrides):
    fields = {
        "title": "Add Two Numbers",
        "description": "Read two numbers and print their sum.",
        "language": "python",
    }
    fields.update(overrides)
    return storage.create_question(test_cases=test_cases, **fields)


def tc(sort_order, stdin="1 2\n", expected_stdout="3\n", is_hidden=False):
    return {
        "stdin": stdin,
        "expected_stdout": expected_stdout,
        "is_hidden": is_hidden,
        "sort_order": sort_order,
    }


# ---------------------------------------------------------------------------
# Initialisation and configuration
# ---------------------------------------------------------------------------
class TestInitialisation:
    def test_creates_tables(self, tmp_path):
        path = tmp_path / "init.db"
        QuestionStorage(str(path))
        with sqlite3.connect(path) as conn:
            tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert {"Questions", "Test_Cases"} <= tables

    def test_init_is_idempotent_and_keeps_data(self, tmp_path):
        path = str(tmp_path / "init.db")
        first = QuestionStorage(path)
        q = make_question(first)
        second = QuestionStorage(path)  # re-runs init_db on the same file
        assert second.get_question(q["id"])["title"] == "Add Two Numbers"

    def test_foreign_keys_enabled(self, storage):
        with storage._transaction() as conn:
            assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1

    def test_db_path_from_env_var(self, tmp_path, monkeypatch):
        path = tmp_path / "from_env.db"
        monkeypatch.setenv(qs.DB_PATH_ENV_VAR, str(path))
        storage = QuestionStorage()
        assert storage.db_path == str(path)
        assert path.exists()

    def test_explicit_path_beats_env_var(self, tmp_path, monkeypatch):
        monkeypatch.setenv(qs.DB_PATH_ENV_VAR, str(tmp_path / "env.db"))
        storage = QuestionStorage(str(tmp_path / "explicit.db"))
        assert storage.db_path == str(tmp_path / "explicit.db")

    def test_shared_env_var_is_mplab_db(self):
        assert qs.DB_PATH_ENV_VAR == "MPLAB_DB"
        assert qs.LEGACY_DB_PATH_ENV_VAR == "MPLAB_LECTURER_DB"

    def test_explicit_path_beats_both_env_vars(self, tmp_path, monkeypatch):
        monkeypatch.setenv("MPLAB_DB", str(tmp_path / "shared.db"))
        monkeypatch.setenv("MPLAB_LECTURER_DB", str(tmp_path / "legacy.db"))
        storage = QuestionStorage(str(tmp_path / "explicit.db"))
        assert storage.db_path == str(tmp_path / "explicit.db")

    def test_mplab_db_beats_legacy_env_var(self, tmp_path, monkeypatch):
        monkeypatch.setenv("MPLAB_DB", str(tmp_path / "shared.db"))
        monkeypatch.setenv("MPLAB_LECTURER_DB", str(tmp_path / "legacy.db"))
        storage = QuestionStorage()
        assert storage.db_path == str(tmp_path / "shared.db")
        assert (tmp_path / "shared.db").exists()
        assert not (tmp_path / "legacy.db").exists()

    def test_legacy_env_var_used_when_mplab_db_unset(self, tmp_path, monkeypatch):
        monkeypatch.delenv("MPLAB_DB", raising=False)
        monkeypatch.setenv("MPLAB_LECTURER_DB", str(tmp_path / "legacy.db"))
        storage = QuestionStorage()
        assert storage.db_path == str(tmp_path / "legacy.db")
        assert (tmp_path / "legacy.db").exists()

    def test_default_path_when_no_env_vars(self, monkeypatch):
        monkeypatch.delenv("MPLAB_DB", raising=False)
        monkeypatch.delenv("MPLAB_LECTURER_DB", raising=False)
        # Don't touch the real default file: stop init_db from opening it.
        monkeypatch.setattr(QuestionStorage, "init_db", lambda self: None)
        assert QuestionStorage().db_path == qs.DEFAULT_DB_PATH

    def test_in_memory_database(self):
        storage = QuestionStorage(":memory:")
        q = make_question(storage, test_cases=[tc(1)])
        assert storage.get_question(q["id"], include_test_cases=True)["test_cases"]
        storage.close()


# ---------------------------------------------------------------------------
# Questions
# ---------------------------------------------------------------------------
class TestQuestions:
    def test_create_question(self, storage):
        q = make_question(storage)
        assert isinstance(q["id"], int)
        assert q["title"] == "Add Two Numbers"
        assert q["description"] == "Read two numbers and print their sum."
        assert q["language"] == "python"
        assert q["created_at"] and q["updated_at"]
        assert q["is_archived"] is False
        assert q["test_cases"] == []

    def test_create_question_with_test_cases(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2, is_hidden=True)])
        assert len(q["test_cases"]) == 2
        assert all(t["question_id"] == q["id"] for t in q["test_cases"])
        assert [t["is_hidden"] for t in q["test_cases"]] == [False, True]

    def test_create_question_is_atomic(self, storage):
        bad = {"stdin": "", "expected_stdout": None, "is_hidden": False, "sort_order": 2}
        with pytest.raises(StorageError):
            make_question(storage, test_cases=[tc(1), bad])
        assert storage.list_questions() == []
        with storage._transaction() as conn:
            assert conn.execute("SELECT COUNT(*) FROM Test_Cases").fetchone()[0] == 0

    def test_ids_are_unique(self, storage):
        ids = {make_question(storage, title=f"Q{i}")["id"] for i in range(3)}
        assert len(ids) == 3

    def test_get_question(self, storage):
        created = make_question(storage)
        fetched = storage.get_question(created["id"])
        assert fetched["id"] == created["id"]
        assert fetched["title"] == created["title"]
        assert "test_cases" not in fetched

    def test_get_question_with_test_cases(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2, is_hidden=True)])
        visible = storage.get_question(q["id"], include_test_cases=True)
        assert [t["is_hidden"] for t in visible["test_cases"]] == [False]
        all_cases = storage.get_question(
            q["id"], include_test_cases=True, include_hidden=True
        )
        assert all_cases["test_cases"] == q["test_cases"]

    def test_list_questions(self, storage):
        assert storage.list_questions() == []
        a = make_question(storage, title="A")
        b = make_question(storage, title="B", language="c")
        listed = storage.list_questions()
        assert [q["id"] for q in listed] == [a["id"], b["id"]]
        assert [q["language"] for q in listed] == ["python", "c"]

    def test_update_question(self, storage):
        q = make_question(storage)
        updated = storage.update_question(
            q["id"], title="New title", description="New desc", language="cpp"
        )
        assert updated["id"] == q["id"]
        assert (updated["title"], updated["description"], updated["language"]) == (
            "New title", "New desc", "cpp",
        )
        assert updated["created_at"] == q["created_at"]
        assert storage.get_question(q["id"])["title"] == "New title"

    def test_partial_update_keeps_other_fields(self, storage):
        q = make_question(storage)
        updated = storage.update_question(q["id"], title="Only title")
        assert updated["title"] == "Only title"
        assert updated["description"] == q["description"]
        assert updated["language"] == q["language"]

    def test_update_refreshes_updated_at(self, storage, monkeypatch):
        monkeypatch.setattr(qs, "_now", lambda: "2026-01-01T00:00:00+00:00")
        q = make_question(storage)
        monkeypatch.setattr(qs, "_now", lambda: "2026-02-02T00:00:00+00:00")
        updated = storage.update_question(q["id"], title="X")
        assert updated["created_at"] == "2026-01-01T00:00:00+00:00"
        assert updated["updated_at"] == "2026-02-02T00:00:00+00:00"

    def test_update_does_not_drop_test_cases(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2, is_hidden=True)])
        before = storage.list_test_cases(q["id"], include_hidden=True)
        storage.update_question(q["id"], title="Renamed", language="java")
        assert storage.list_test_cases(q["id"], include_hidden=True) == before

    def test_update_with_test_cases_none_keeps_existing(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2, is_hidden=True)])
        before = storage.list_test_cases(q["id"], include_hidden=True)
        storage.update_question(q["id"], title="Renamed", test_cases=None)
        assert storage.list_test_cases(q["id"], include_hidden=True) == before

    def test_update_with_test_cases_replaces_them_and_details(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2, is_hidden=True)])
        other = make_question(storage, title="Other", test_cases=[tc(1)])
        other_before = storage.list_test_cases(other["id"], include_hidden=True)

        updated = storage.update_question(
            q["id"],
            title="New title",
            max_mark=20,
            test_cases=[
                tc(1, stdin="3 4\n", expected_stdout="7\n"),
                tc(2, stdin="5 5\n", expected_stdout="10\n", is_hidden=True),
                tc(3, stdin="0 0\n", expected_stdout="0\n"),
            ],
        )
        assert updated["id"] == q["id"]
        assert updated["title"] == "New title"
        assert updated["max_mark"] == 20
        assert "test_cases" not in updated

        stored = storage.get_question(q["id"])
        assert stored["title"] == "New title"
        assert stored["max_mark"] == 20
        cases = storage.list_test_cases(q["id"], include_hidden=True)
        assert [(c["stdin"], c["expected_stdout"], c["is_hidden"], c["sort_order"]) for c in cases] == [
            ("3 4\n", "7\n", False, 1),
            ("5 5\n", "10\n", True, 2),
            ("0 0\n", "0\n", False, 3),
        ]
        assert all(c["question_id"] == q["id"] for c in cases)
        # Other questions' test cases are untouched.
        assert storage.list_test_cases(other["id"], include_hidden=True) == other_before

    def test_update_with_test_cases_only_keeps_details(self, storage):
        q = make_question(storage, test_cases=[tc(1)])
        updated = storage.update_question(q["id"], test_cases=[tc(1, stdin="9 9\n")])
        assert updated["title"] == q["title"]
        assert updated["description"] == q["description"]
        assert updated["language"] == q["language"]
        cases = storage.list_test_cases(q["id"], include_hidden=True)
        assert [c["stdin"] for c in cases] == ["9 9\n"]

    def test_failed_test_case_replacement_rolls_back_details_and_cases(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2, is_hidden=True)])
        question_before = storage.get_question(q["id"])
        cases_before = storage.list_test_cases(q["id"], include_hidden=True)
        # expected_stdout=None violates NOT NULL, after the first new case
        # has already been inserted.
        bad = {"stdin": "", "expected_stdout": None, "is_hidden": False, "sort_order": 2}
        with pytest.raises(StorageError):
            storage.update_question(
                q["id"],
                title="Should not stick",
                language="java",
                test_cases=[tc(1, stdin="new\n"), bad],
            )
        assert storage.get_question(q["id"]) == question_before
        assert storage.list_test_cases(q["id"], include_hidden=True) == cases_before

    def test_update_unknown_question_with_test_cases_raises(self, storage):
        with pytest.raises(QuestionNotFoundError):
            storage.update_question(UNKNOWN_ID, title="x", test_cases=[tc(1)])
        with storage._transaction() as conn:
            assert conn.execute("SELECT COUNT(*) FROM Test_Cases").fetchone()[0] == 0

    def test_delete_question(self, storage):
        q = make_question(storage)
        storage.delete_question(q["id"])
        with pytest.raises(QuestionNotFoundError):
            storage.get_question(q["id"])
        assert storage.list_questions() == []

    def test_delete_question_cascades_test_cases(self, storage):
        # Current (provisional) policy: CASCADE. Update this test if the
        # team picks a different deletion policy.
        q = make_question(storage, test_cases=[tc(1), tc(2)])
        tc_ids = [t["id"] for t in q["test_cases"]]
        storage.delete_question(q["id"])
        for tc_id in tc_ids:
            with pytest.raises(TestCaseNotFoundError):
                storage.get_test_case(tc_id)

    def test_delete_question_leaves_other_questions(self, storage):
        keep = make_question(storage, title="Keep", test_cases=[tc(1)])
        drop = make_question(storage, title="Drop", test_cases=[tc(1)])
        storage.delete_question(drop["id"])
        assert [q["id"] for q in storage.list_questions()] == [keep["id"]]
        assert len(storage.list_test_cases(keep["id"])) == 1

    def test_ids_not_reused_after_delete(self, storage):
        first = make_question(storage)
        storage.delete_question(first["id"])
        second = make_question(storage)
        assert second["id"] > first["id"]


# ---------------------------------------------------------------------------
# Test cases
# ---------------------------------------------------------------------------
class TestTestCases:
    def test_add_test_case(self, storage):
        q = make_question(storage)
        t = storage.add_test_case(q["id"], "5 10\n", "15\n", True, 1)
        assert t == {
            "id": t["id"],
            "question_id": q["id"],
            "stdin": "5 10\n",
            "expected_stdout": "15\n",
            "is_hidden": True,
            "sort_order": 1,
        }

    def test_get_test_case(self, storage):
        q = make_question(storage)
        t = storage.add_test_case(q["id"], "", "hi\n", False, 1)
        assert storage.get_test_case(t["id"]) == t

    def test_list_test_cases_ordered_by_sort_order(self, storage):
        q = make_question(storage)
        for order in (3, 1, 2):
            storage.add_test_case(q["id"], f"in{order}", f"out{order}", False, order)
        listed = storage.list_test_cases(q["id"])
        assert [t["sort_order"] for t in listed] == [1, 2, 3]
        assert [t["stdin"] for t in listed] == ["in1", "in2", "in3"]

    def test_equal_sort_order_falls_back_to_id(self, storage):
        q = make_question(storage)
        a = storage.add_test_case(q["id"], "a", "a", False, 1)
        b = storage.add_test_case(q["id"], "b", "b", False, 1)
        assert [t["id"] for t in storage.list_test_cases(q["id"])] == [a["id"], b["id"]]

    def test_list_test_cases_only_for_that_question(self, storage):
        q1 = make_question(storage, test_cases=[tc(1)])
        q2 = make_question(storage, test_cases=[tc(1), tc(2)])
        assert len(storage.list_test_cases(q1["id"])) == 1
        assert len(storage.list_test_cases(q2["id"])) == 2

    def test_list_test_cases_empty(self, storage):
        q = make_question(storage)
        assert storage.list_test_cases(q["id"]) == []

    def test_list_visible_test_cases_only(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2, is_hidden=True), tc(3)])
        visible = storage.list_test_cases(q["id"])
        assert [t["sort_order"] for t in visible] == [1, 3]
        all_cases = storage.list_test_cases(q["id"], include_hidden=True)
        assert [t["sort_order"] for t in all_cases] == [1, 2, 3]
        assert [t["is_hidden"] for t in all_cases] == [False, True, False]

    def test_hidden_status_is_preserved(self, storage):
        q = make_question(storage)
        t = storage.add_test_case(q["id"], "x", "y", True, 1)
        assert storage.get_test_case(t["id"])["is_hidden"] is True

    def test_update_test_case(self, storage):
        q = make_question(storage, test_cases=[tc(1)])
        t = q["test_cases"][0]
        updated = storage.update_test_case(
            t["id"], stdin="9 9\n", expected_stdout="18\n", is_hidden=True, sort_order=5
        )
        assert updated == {
            "id": t["id"],
            "question_id": q["id"],
            "stdin": "9 9\n",
            "expected_stdout": "18\n",
            "is_hidden": True,
            "sort_order": 5,
        }
        assert storage.get_test_case(t["id"]) == updated

    def test_partial_update_and_empty_string(self, storage):
        q = make_question(storage, test_cases=[tc(1, stdin="abc")])
        t = q["test_cases"][0]
        updated = storage.update_test_case(t["id"], stdin="")
        assert updated["stdin"] == ""
        assert updated["expected_stdout"] == t["expected_stdout"]
        assert updated["sort_order"] == 1

    def test_update_test_case_can_unhide(self, storage):
        q = make_question(storage, test_cases=[tc(1, is_hidden=True)])
        updated = storage.update_test_case(q["test_cases"][0]["id"], is_hidden=False)
        assert updated["is_hidden"] is False

    def test_update_test_case_reorders(self, storage):
        q = make_question(storage, test_cases=[tc(1, stdin="first"), tc(2, stdin="second")])
        storage.update_test_case(q["test_cases"][0]["id"], sort_order=3)
        assert [t["stdin"] for t in storage.list_test_cases(q["id"])] == ["second", "first"]

    def test_delete_test_case(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2)])
        first, second = q["test_cases"]
        storage.delete_test_case(first["id"])
        assert storage.list_test_cases(q["id"]) == [second]
        assert storage.get_question(q["id"])["id"] == q["id"]  # question untouched

    def test_replaced_test_case_ids_are_not_reused(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2)])
        old_ids = {t["id"] for t in q["test_cases"]}
        storage.update_question(q["id"], test_cases=[tc(1), tc(2)])
        new_ids = {t["id"] for t in storage.list_test_cases(q["id"], include_hidden=True)}
        assert new_ids.isdisjoint(old_ids)
        assert min(new_ids) > max(old_ids)

    def test_deleted_test_case_id_is_not_reused(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2)])
        last = q["test_cases"][-1]
        storage.delete_test_case(last["id"])
        added = storage.add_test_case(q["id"], "x", "y", False, 3)
        assert added["id"] > last["id"]
        with pytest.raises(TestCaseNotFoundError):
            storage.get_test_case(last["id"])


# ---------------------------------------------------------------------------
# Unknown IDs
# ---------------------------------------------------------------------------
class TestUnknownIds:
    @pytest.mark.parametrize(
        "call",
        [
            lambda s: s.get_question(UNKNOWN_ID),
            lambda s: s.update_question(UNKNOWN_ID, title="x"),
            lambda s: s.update_question(UNKNOWN_ID),
            lambda s: s.delete_question(UNKNOWN_ID),
            lambda s: s.add_test_case(UNKNOWN_ID, "", "", False, 1),
            lambda s: s.list_test_cases(UNKNOWN_ID),
        ],
        ids=["get", "update", "update-no-fields", "delete", "add_test_case", "list_test_cases"],
    )
    def test_unknown_question(self, storage, call):
        with pytest.raises(QuestionNotFoundError) as info:
            call(storage)
        assert info.value.question_id == UNKNOWN_ID

    @pytest.mark.parametrize(
        "call",
        [
            lambda s: s.get_test_case(UNKNOWN_ID),
            lambda s: s.update_test_case(UNKNOWN_ID, stdin="x"),
            lambda s: s.update_test_case(UNKNOWN_ID),
            lambda s: s.delete_test_case(UNKNOWN_ID),
        ],
        ids=["get", "update", "update-no-fields", "delete"],
    )
    def test_unknown_test_case(self, storage, call):
        with pytest.raises(TestCaseNotFoundError) as info:
            call(storage)
        assert info.value.test_case_id == UNKNOWN_ID

    def test_not_found_errors_share_base_classes(self):
        assert issubclass(QuestionNotFoundError, NotFoundError)
        assert issubclass(TestCaseNotFoundError, NotFoundError)
        assert issubclass(NotFoundError, StorageError)

    def test_failed_add_leaves_no_orphan(self, storage):
        with pytest.raises(QuestionNotFoundError):
            storage.add_test_case(UNKNOWN_ID, "", "", False, 1)
        with storage._transaction() as conn:
            assert conn.execute("SELECT COUNT(*) FROM Test_Cases").fetchone()[0] == 0


# ---------------------------------------------------------------------------
# Database errors and referential integrity
# ---------------------------------------------------------------------------
class TestDatabaseErrors:
    def test_unopenable_path_raises_storage_error(self, tmp_path):
        with pytest.raises(StorageError) as info:
            QuestionStorage(str(tmp_path / "no_such_dir" / "q.db"))
        assert isinstance(info.value.__cause__, sqlite3.Error)

    def test_corrupt_file_raises_storage_error(self, tmp_path):
        path = tmp_path / "corrupt.db"
        path.write_bytes(b"this is not an sqlite database" * 100)
        with pytest.raises(StorageError):
            QuestionStorage(str(path))

    def test_missing_required_question_field(self, storage):
        with pytest.raises(StorageError):
            storage.create_question(title=None, description="d", language="python")
        assert storage.list_questions() == []

    def test_missing_required_test_case_field(self, storage):
        q = make_question(storage)
        with pytest.raises(StorageError):
            storage.add_test_case(q["id"], "in", None, False, 1)
        with pytest.raises(StorageError):
            storage.create_question("t", "d", "python", test_cases=[{"stdin": "x"}])

    def test_foreign_key_enforced_at_db_level(self, storage):
        # Even bypassing add_test_case's existence check, SQLite rejects
        # a test case pointing at a non-existent question.
        with pytest.raises(StorageError) as info:
            with storage._transaction() as conn:
                conn.execute(
                    "INSERT INTO Test_Cases (question_id, stdin, expected_stdout, is_hidden, sort_order) "
                    "VALUES (?, '', '', 0, 1)",
                    (UNKNOWN_ID,),
                )
        assert isinstance(info.value.__cause__, sqlite3.IntegrityError)

    def test_error_rolls_back_transaction(self, storage):
        q = make_question(storage)
        with pytest.raises(StorageError):
            with storage._transaction() as conn:
                conn.execute("UPDATE Questions SET title = 'changed' WHERE id = ?", (q["id"],))
                conn.execute("INSERT INTO Questions (title) VALUES (NULL)")
        assert storage.get_question(q["id"])["title"] == "Add Two Numbers"

    def test_integer_too_large_raises_storage_error(self, storage):
        with pytest.raises(StorageError) as info:
            make_question(storage, max_mark=2**63)
        assert isinstance(info.value.__cause__, OverflowError)
        assert storage.list_questions() == []

    def test_unencodable_text_raises_storage_error(self, storage):
        with pytest.raises(StorageError) as info:
            make_question(storage, title="bad \ud800 title")
        assert isinstance(info.value.__cause__, UnicodeEncodeError)
        assert storage.list_questions() == []

    def test_overflow_rolls_back_test_case_replacement(self, storage):
        q = make_question(storage, test_cases=[tc(1)])
        with pytest.raises(StorageError):
            storage.update_question(q["id"], test_cases=[tc(2**63)])
        assert storage.list_test_cases(q["id"]) == q["test_cases"]

    def test_storage_error_after_table_dropped(self, storage):
        q = make_question(storage)
        with storage._transaction() as conn:
            conn.execute("DROP TABLE Test_Cases")
        with pytest.raises(StorageError):
            storage.list_test_cases(q["id"])


# ---------------------------------------------------------------------------
# Archiving (README Section 3.3 / 10.1 / 10.2)
# ---------------------------------------------------------------------------
class TestArchiving:
    def test_archive_question(self, storage):
        q = make_question(storage)
        archived = storage.archive_question(q["id"])
        assert archived["id"] == q["id"]
        assert archived["is_archived"] is True
        assert (archived["title"], archived["description"], archived["language"]) == (
            q["title"], q["description"], q["language"],
        )

    def test_unarchive_question(self, storage):
        q = make_question(storage)
        storage.archive_question(q["id"])
        restored = storage.unarchive_question(q["id"])
        assert restored["is_archived"] is False
        assert storage.get_question(q["id"])["is_archived"] is False

    def test_archived_question_still_retrievable(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2, is_hidden=True)])
        storage.archive_question(q["id"])
        fetched = storage.get_question(
            q["id"], include_test_cases=True, include_hidden=True
        )
        assert fetched["id"] == q["id"]
        assert fetched["is_archived"] is True
        assert fetched["test_cases"] == q["test_cases"]

    def test_archive_keeps_test_cases(self, storage):
        q = make_question(storage, test_cases=[tc(1), tc(2, is_hidden=True)])
        storage.archive_question(q["id"])
        assert storage.list_test_cases(q["id"], include_hidden=True) == q["test_cases"]
        for t in q["test_cases"]:
            assert storage.get_test_case(t["id"]) == t

    def test_list_excludes_archived_by_default(self, storage):
        a = make_question(storage, title="A")
        b = make_question(storage, title="B")
        c = make_question(storage, title="C")
        storage.archive_question(b["id"])
        assert [q["id"] for q in storage.list_questions()] == [a["id"], c["id"]]
        assert all(q["is_archived"] is False for q in storage.list_questions())

    def test_list_with_include_archived(self, storage):
        a = make_question(storage, title="A")
        b = make_question(storage, title="B")
        storage.archive_question(b["id"])
        listed = storage.list_questions(include_archived=True)
        assert [(q["id"], q["is_archived"]) for q in listed] == [
            (a["id"], False), (b["id"], True),
        ]

    def test_unarchived_question_listed_again(self, storage):
        q = make_question(storage)
        storage.archive_question(q["id"])
        assert storage.list_questions() == []
        storage.unarchive_question(q["id"])
        assert [x["id"] for x in storage.list_questions()] == [q["id"]]

    def test_archive_is_idempotent(self, storage, monkeypatch):
        q = make_question(storage)
        monkeypatch.setattr(qs, "_now", lambda: "2026-03-03T00:00:00+00:00")
        first = storage.archive_question(q["id"])
        monkeypatch.setattr(qs, "_now", lambda: "2026-04-04T00:00:00+00:00")
        second = storage.archive_question(q["id"])
        assert second == first  # no change, updated_at not bumped
        assert second["updated_at"] == "2026-03-03T00:00:00+00:00"

    def test_unarchive_active_question_is_noop(self, storage):
        q = make_question(storage)
        result = storage.unarchive_question(q["id"])
        assert result["is_archived"] is False
        assert result["updated_at"] == q["updated_at"]

    def test_archive_refreshes_updated_at(self, storage, monkeypatch):
        monkeypatch.setattr(qs, "_now", lambda: "2026-01-01T00:00:00+00:00")
        q = make_question(storage)
        monkeypatch.setattr(qs, "_now", lambda: "2026-02-02T00:00:00+00:00")
        archived = storage.archive_question(q["id"])
        assert archived["created_at"] == "2026-01-01T00:00:00+00:00"
        assert archived["updated_at"] == "2026-02-02T00:00:00+00:00"

    def test_update_keeps_archive_status(self, storage):
        q = make_question(storage)
        storage.archive_question(q["id"])
        assert storage.update_question(q["id"], title="Renamed")["is_archived"] is True

    def test_archive_does_not_affect_other_questions(self, storage):
        a = make_question(storage, title="A")
        b = make_question(storage, title="B")
        storage.archive_question(a["id"])
        assert storage.get_question(b["id"])["is_archived"] is False

    @pytest.mark.parametrize("method", ["archive_question", "unarchive_question"])
    def test_unknown_id(self, storage, method):
        with pytest.raises(QuestionNotFoundError) as info:
            getattr(storage, method)(UNKNOWN_ID)
        assert info.value.question_id == UNKNOWN_ID


# ---------------------------------------------------------------------------
# Migration of databases created before is_archived (README Section 10.3)
# ---------------------------------------------------------------------------
# Exact Phase 1 schema, i.e. what databases created before the archive
# change look like.
PHASE1_SCHEMA = """
CREATE TABLE Questions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    title       TEXT NOT NULL,
    description TEXT NOT NULL,
    language    TEXT NOT NULL,
    created_at  TIMESTAMP,
    updated_at  TIMESTAMP
);
CREATE TABLE Test_Cases (
    id              INTEGER PRIMARY KEY,
    question_id     INTEGER NOT NULL
                    REFERENCES Questions(id) ON DELETE CASCADE,
    stdin           TEXT NOT NULL,
    expected_stdout TEXT NOT NULL,
    is_hidden       BOOLEAN NOT NULL,
    sort_order      INTEGER NOT NULL
);
CREATE INDEX idx_test_cases_question_order ON Test_Cases (question_id, sort_order);
"""


@pytest.fixture
def phase1_db(tmp_path):
    """A Phase 1 database (no is_archived) with data and a gap in the IDs."""
    path = tmp_path / "phase1.db"
    with sqlite3.connect(path) as conn:
        conn.executescript(PHASE1_SCHEMA)
        conn.executemany(
            "INSERT INTO Questions (id, title, description, language, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [
                (1, "Q1", "D1", "python", "2026-12-01T00:00:00+00:00", "2026-12-02T00:00:00+00:00"),
                (2, "Q2", "D2", "c", "2026-12-01T00:00:00+00:00", "2026-12-01T00:00:00+00:00"),
                (3, "Q3", "D3", "cpp", "2026-12-03T00:00:00+00:00", "2026-12-03T00:00:00+00:00"),
            ],
        )
        conn.execute("DELETE FROM Questions WHERE id = 2")  # leaves an ID gap
        conn.executemany(
            "INSERT INTO Test_Cases (id, question_id, stdin, expected_stdout, is_hidden, sort_order) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [
                (10, 1, "1 2\n", "3\n", 0, 2),
                (11, 1, "5 5\n", "10\n", 1, 1),
                (12, 3, "", "hi\n", 0, 1),
            ],
        )
    conn.close()
    return path


def _columns(path):
    with sqlite3.connect(path) as conn:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(Questions)")]
    conn.close()
    return cols


class TestMigration:
    def test_migration_adds_is_archived(self, phase1_db):
        assert "is_archived" not in _columns(phase1_db)
        QuestionStorage(str(phase1_db))
        assert "is_archived" in _columns(phase1_db)

    def test_existing_questions_intact_and_active(self, phase1_db):
        storage = QuestionStorage(str(phase1_db))
        assert storage.list_questions() == [
            {
                "id": 1, "title": "Q1", "description": "D1", "language": "python",
                "max_mark": None, "is_archived": False,
                "created_at": "2026-12-01T00:00:00+00:00",
                "updated_at": "2026-12-02T00:00:00+00:00",
            },
            {
                "id": 3, "title": "Q3", "description": "D3", "language": "cpp",
                "max_mark": None, "is_archived": False,
                "created_at": "2026-12-03T00:00:00+00:00",
                "updated_at": "2026-12-03T00:00:00+00:00",
            },
        ]

    def test_ids_unchanged_and_not_reused(self, phase1_db):
        storage = QuestionStorage(str(phase1_db))
        assert [q["id"] for q in storage.list_questions(include_archived=True)] == [1, 3]
        with pytest.raises(QuestionNotFoundError):
            storage.get_question(2)
        # AUTOINCREMENT counter survives: the next ID is 4, never a reused 2.
        assert make_question(storage)["id"] == 4

    def test_test_cases_intact(self, phase1_db):
        storage = QuestionStorage(str(phase1_db))
        assert storage.list_test_cases(1, include_hidden=True) == [
            {"id": 11, "question_id": 1, "stdin": "5 5\n", "expected_stdout": "10\n",
             "is_hidden": True, "sort_order": 1},
            {"id": 10, "question_id": 1, "stdin": "1 2\n", "expected_stdout": "3\n",
             "is_hidden": False, "sort_order": 2},
        ]
        assert [case["id"] for case in storage.list_test_cases(1)] == [10]
        assert [t["id"] for t in storage.list_test_cases(3)] == [12]

    def test_migrated_questions_can_be_archived(self, phase1_db):
        storage = QuestionStorage(str(phase1_db))
        storage.archive_question(1)
        assert [q["id"] for q in storage.list_questions()] == [3]
        assert storage.get_question(1)["is_archived"] is True

    def test_init_on_migrated_db_is_idempotent(self, phase1_db):
        storage = QuestionStorage(str(phase1_db))
        storage.archive_question(1)
        again = QuestionStorage(str(phase1_db))
        again.init_db()
        assert _columns(phase1_db).count("is_archived") == 1
        assert again.get_question(1)["is_archived"] is True  # not reset to False
        assert again.list_test_cases(1, include_hidden=True) == [
            {"id": 11, "question_id": 1, "stdin": "5 5\n", "expected_stdout": "10\n",
             "is_hidden": True, "sort_order": 1},
            {"id": 10, "question_id": 1, "stdin": "1 2\n", "expected_stdout": "3\n",
             "is_hidden": False, "sort_order": 2},
        ]

    def test_new_database_has_is_archived(self, tmp_path):
        path = tmp_path / "new.db"
        QuestionStorage(str(path))
        assert "is_archived" in _columns(path)

    def test_is_archived_cannot_be_null(self, storage):
        q = make_question(storage)
        with pytest.raises(StorageError):
            with storage._transaction() as conn:
                conn.execute("UPDATE Questions SET is_archived = NULL WHERE id = ?", (q["id"],))


# ---------------------------------------------------------------------------
# max_mark (agreed with Group 5; validated later, not by storage)
# ---------------------------------------------------------------------------
class TestMaxMark:
    def test_create_question_with_max_mark(self, storage):
        q = make_question(storage, max_mark=10)
        assert q["max_mark"] == 10
        assert storage.get_question(q["id"])["max_mark"] == 10

    def test_max_mark_defaults_to_none(self, storage):
        q = make_question(storage)
        assert q["max_mark"] is None
        assert storage.get_question(q["id"])["max_mark"] is None

    def test_max_mark_returned_everywhere(self, storage):
        q = make_question(storage, test_cases=[tc(1)], max_mark=5)
        assert storage.get_question(
            q["id"], include_test_cases=True, include_hidden=True
        )["max_mark"] == 5
        assert [x["max_mark"] for x in storage.list_questions()] == [5]
        assert storage.archive_question(q["id"])["max_mark"] == 5
        assert storage.list_questions(include_archived=True)[0]["max_mark"] == 5

    def test_update_max_mark(self, storage):
        q = make_question(storage, test_cases=[tc(1)], max_mark=10)
        updated = storage.update_question(q["id"], max_mark=20)
        assert updated["max_mark"] == 20
        assert updated["title"] == q["title"]
        assert storage.get_question(q["id"])["max_mark"] == 20
        assert storage.list_test_cases(q["id"], include_hidden=True) == q["test_cases"]

    def test_update_sets_max_mark_on_question_without_one(self, storage):
        q = make_question(storage)
        assert storage.update_question(q["id"], max_mark=7)["max_mark"] == 7

    def test_update_without_max_mark_keeps_it(self, storage):
        q = make_question(storage, max_mark=10)
        assert storage.update_question(q["id"], title="Renamed")["max_mark"] == 10

    def test_storage_does_not_validate_max_mark(self, storage):
        # Validation (positive integer) is question_validation.py's job.
        assert make_question(storage, max_mark=0)["max_mark"] == 0


# ---------------------------------------------------------------------------
# Migration of databases created before max_mark
# ---------------------------------------------------------------------------
# Schema with is_archived but without max_mark.
PRE_MAX_MARK_SCHEMA = PHASE1_SCHEMA.replace(
    "    language    TEXT NOT NULL,\n",
    "    language    TEXT NOT NULL,\n    is_archived BOOLEAN NOT NULL DEFAULT 0,\n",
)


@pytest.fixture
def pre_max_mark_db(tmp_path):
    """A database with is_archived but no max_mark, with data and an ID gap."""
    path = tmp_path / "pre_max_mark.db"
    with sqlite3.connect(path) as conn:
        conn.executescript(PRE_MAX_MARK_SCHEMA)
        conn.executemany(
            "INSERT INTO Questions "
            "(id, title, description, language, is_archived, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (1, "Q1", "D1", "python", 0, "2026-12-01T00:00:00+00:00", "2026-12-02T00:00:00+00:00"),
                (2, "Q2", "D2", "c", 0, "2026-12-01T00:00:00+00:00", "2026-12-01T00:00:00+00:00"),
                (3, "Q3", "D3", "cpp", 1, "2026-12-03T00:00:00+00:00", "2026-12-03T00:00:00+00:00"),
            ],
        )
        conn.execute("DELETE FROM Questions WHERE id = 2")  # leaves an ID gap
        conn.executemany(
            "INSERT INTO Test_Cases (id, question_id, stdin, expected_stdout, is_hidden, sort_order) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [
                (10, 1, "1 2\n", "3\n", 0, 2),
                (11, 1, "5 5\n", "10\n", 1, 1),
                (12, 3, "", "hi\n", 0, 1),
            ],
        )
    conn.close()
    return path


class TestMaxMarkMigration:
    def test_migration_adds_max_mark(self, pre_max_mark_db):
        assert "is_archived" in _columns(pre_max_mark_db)
        assert "max_mark" not in _columns(pre_max_mark_db)
        QuestionStorage(str(pre_max_mark_db))
        assert "max_mark" in _columns(pre_max_mark_db)

    def test_existing_questions_intact_with_null_max_mark(self, pre_max_mark_db):
        storage = QuestionStorage(str(pre_max_mark_db))
        assert storage.list_questions(include_archived=True) == [
            {
                "id": 1, "title": "Q1", "description": "D1", "language": "python",
                "max_mark": None, "is_archived": False,
                "created_at": "2026-12-01T00:00:00+00:00",
                "updated_at": "2026-12-02T00:00:00+00:00",
            },
            {
                "id": 3, "title": "Q3", "description": "D3", "language": "cpp",
                "max_mark": None, "is_archived": True,
                "created_at": "2026-12-03T00:00:00+00:00",
                "updated_at": "2026-12-03T00:00:00+00:00",
            },
        ]

    def test_ids_and_test_cases_preserved(self, pre_max_mark_db):
        storage = QuestionStorage(str(pre_max_mark_db))
        assert storage.list_test_cases(1, include_hidden=True) == [
            {"id": 11, "question_id": 1, "stdin": "5 5\n", "expected_stdout": "10\n",
             "is_hidden": True, "sort_order": 1},
            {"id": 10, "question_id": 1, "stdin": "1 2\n", "expected_stdout": "3\n",
             "is_hidden": False, "sort_order": 2},
        ]
        assert [t["id"] for t in storage.list_test_cases(3)] == [12]
        with pytest.raises(QuestionNotFoundError):
            storage.get_question(2)
        assert make_question(storage)["id"] == 4  # AUTOINCREMENT counter survives

    def test_migrated_question_max_mark_can_be_set(self, pre_max_mark_db):
        storage = QuestionStorage(str(pre_max_mark_db))
        assert storage.update_question(1, max_mark=10)["max_mark"] == 10

    def test_migration_is_idempotent(self, pre_max_mark_db):
        storage = QuestionStorage(str(pre_max_mark_db))
        storage.update_question(1, max_mark=10)
        again = QuestionStorage(str(pre_max_mark_db))
        again.init_db()
        assert _columns(pre_max_mark_db).count("max_mark") == 1
        assert again.get_question(1)["max_mark"] == 10  # not reset to None
        assert [t["id"] for t in again.list_test_cases(1, include_hidden=True)] == [11, 10]

    def test_phase1_database_gets_both_columns(self, phase1_db):
        QuestionStorage(str(phase1_db))
        cols = _columns(phase1_db)
        assert cols.count("is_archived") == 1
        assert cols.count("max_mark") == 1

    def test_new_database_has_max_mark(self, tmp_path):
        path = tmp_path / "new.db"
        QuestionStorage(str(path))
        assert "max_mark" in _columns(path)
