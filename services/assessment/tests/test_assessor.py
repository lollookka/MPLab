import pytest

from services.assessment.assessor import AssessmentValidationError, assess_submission, sanitize_results_for_student

SAMPLE_GRADING = {
    "question_id": 1,
    "language": "javascript",
    "max_mark": 10,
    "test_cases": [
        {
            "id": 10,
            "stdin": "",
            "expected_stdout": "1\n",
            "is_hidden": False,
            "sort_order": 2,
        },
        {
            "id": 11,
            "stdin": "x",
            "expected_stdout": "x\n",
            "is_hidden": True,
            "sort_order": 1,
        },
    ],
}


def test_all_pass_scores_full_mark():
    def execute_fn(**_kwargs):
        return {"status": "success", "stdout": "x\n" if _kwargs.get("stdin") else "1\n", "stderr": ""}

    out = assess_submission("code", SAMPLE_GRADING, execute_fn=execute_fn)
    assert out["overall_status"] == "graded"
    assert out["compile_stderr"] is None
    assert out["graded_at"].endswith("Z")
    assert out["passed"] == 2
    assert out["total"] == 2
    assert out["score"] == 10.0
    assert [r["test_case_id"] for r in out["results"]] == [11, 10]
    assert out["results"][0]["stdin"] == "x"
    assert out["results"][0]["execution_time_ms"] is None or isinstance(
        out["results"][0]["execution_time_ms"], (int, type(None))
    )


def test_wrong_stdout_fails_visible_case():
    def execute_fn(**_kwargs):
        return {"status": "success", "stdout": "wrong\n", "stderr": ""}

    out = assess_submission("code", SAMPLE_GRADING, execute_fn=execute_fn)
    assert out["passed"] == 0
    assert out["score"] == 0.0
    visible = next(r for r in out["results"] if not r["is_hidden"])
    assert "Output did not match" in visible["message"]


def test_compile_error_message_on_visible_case():
    def execute_fn(**_kwargs):
        return {"status": "compile_error", "stdout": "", "stderr": "SyntaxError: oops\nline 1"}

    grading = {
        "question_id": 2,
        "language": "python",
        "max_mark": 5,
        "test_cases": [
            {
                "id": 1,
                "stdin": "",
                "expected_stdout": "",
                "is_hidden": False,
                "sort_order": 1,
            }
        ],
    }
    out = assess_submission("bad", grading, execute_fn=execute_fn)
    assert out["overall_status"] == "compile_error"
    assert out["passed"] == 0
    assert out["score"] == 0.0
    assert "SyntaxError: oops" in out["compile_stderr"]
    assert out["results"][0]["message"] == "SyntaxError: oops"
    assert out["results"][0]["stderr"] == "SyntaxError: oops\nline 1"


def test_hidden_failure_message_is_generic():
    def execute_fn(**_kwargs):
        return {"status": "success", "stdout": "nope\n", "stderr": ""}

    out = assess_submission("code", SAMPLE_GRADING, execute_fn=execute_fn)
    hidden = next(r for r in out["results"] if r["is_hidden"])
    assert not hidden["passed"]
    assert hidden["message"] == "Hidden test case failed."

    safe = sanitize_results_for_student(out["results"])
    hidden_safe = next(r for r in safe if r["test_case_id"] == 11)
    assert hidden_safe["message"] == "Hidden test case failed."
    assert "stdin" not in hidden_safe
    assert "expected_stdout" not in hidden_safe


def test_compile_error_adds_placeholder_rows_and_stops_executing():
    calls = []

    def execute_fn(**_kwargs):
        calls.append(1)
        return {"status": "compile_error", "stdout": "", "stderr": "SyntaxError: bad", "exit_code": None}

    grading = {
        "question_id": 9,
        "language": "python",
        "max_mark": 10,
        "test_cases": [
            {"id": 1, "stdin": "", "expected_stdout": "1\n", "is_hidden": False, "sort_order": 1},
            {"id": 2, "stdin": "2", "expected_stdout": "2\n", "is_hidden": False, "sort_order": 2},
            {"id": 3, "stdin": "3", "expected_stdout": "3\n", "is_hidden": True, "sort_order": 3},
        ],
    }
    out = assess_submission("bad", grading, execute_fn=execute_fn)
    assert len(calls) == 1
    assert out["overall_status"] == "compile_error"
    assert out["compile_stderr"] == "SyntaxError: bad"
    assert out["passed"] == 0
    assert out["total"] == 3
    assert len(out["results"]) == 3
    assert out["results"][0]["status"] == "compile_error"
    assert out["results"][1]["message"] == "Not run: code did not compile"
    assert out["results"][1]["actual_stdout"] is None
    assert out["results"][1]["stderr"] is None
    assert out["results"][1]["stdin"] == "2"
    assert out["results"][2]["expected_stdout"] == "3\n"


def test_compile_error_after_pass_clears_earlier_passed_flags():
    def execute_fn(**kwargs):
        if kwargs.get("stdin") == "":
            return {
                "status": "success",
                "stdout": "1\n",
                "stderr": "",
                "exit_code": 0,
                "execution_time_ms": 1,
            }
        return {"status": "compile_error", "stdout": "", "stderr": "SyntaxError: later"}

    grading = {
        "question_id": 10,
        "language": "python",
        "max_mark": 10,
        "test_cases": [
            {"id": 1, "stdin": "", "expected_stdout": "1\n", "is_hidden": False, "sort_order": 1},
            {"id": 2, "stdin": "x", "expected_stdout": "x\n", "is_hidden": False, "sort_order": 2},
        ],
    }
    out = assess_submission("code", grading, execute_fn=execute_fn)
    assert out["overall_status"] == "compile_error"
    assert out["passed"] == 0
    assert all(not r["passed"] for r in out["results"])


def test_empty_test_list_raises():
    grading = {"question_id": 3, "language": "go", "max_mark": 8, "test_cases": []}
    with pytest.raises(AssessmentValidationError, match="no test cases"):
        assess_submission(
            "code",
            grading,
            execute_fn=lambda **_k: {"status": "success", "stdout": "", "stderr": ""},
        )


@pytest.mark.parametrize("bad_mark", [0, -10, 10.5, True])
def test_invalid_max_mark_raises(bad_mark):
    grading = {
        "question_id": 4,
        "language": "javascript",
        "max_mark": bad_mark,
        "test_cases": [
            {
                "id": 1,
                "stdin": "",
                "expected_stdout": "",
                "is_hidden": False,
                "sort_order": 1,
            }
        ],
    }
    with pytest.raises(AssessmentValidationError, match="max_mark"):
        assess_submission("code", grading, execute_fn=lambda **_k: {"status": "success", "stdout": "", "stderr": ""})