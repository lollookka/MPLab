from services.assessment.assessor import assess_submission, sanitize_results_for_student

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
    assert out["passed"] == 2
    assert out["total"] == 2
    assert out["score"] == 10.0
    assert [r["test_case_id"] for r in out["results"]] == [11, 10]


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
    assert out["passed"] == 0
    assert out["results"][0]["message"] == "SyntaxError: oops"


def test_hidden_failure_message_is_generic():
    def execute_fn(**_kwargs):
        return {"status": "success", "stdout": "nope\n", "stderr": ""}

    out = assess_submission("code", SAMPLE_GRADING, execute_fn=execute_fn)
    hidden = next(r for r in out["results"] if r["is_hidden"])
    assert not hidden["passed"]
    assert hidden["message"] == "Hidden test case failed."

    safe = sanitize_results_for_student(out["results"])
    assert safe[0]["message"] == "Hidden test case failed."


def test_empty_test_list_scores_zero():
    grading = {"question_id": 3, "language": "go", "max_mark": 8, "test_cases": []}
    out = assess_submission("code", grading, execute_fn=lambda **_k: {"status": "success", "stdout": "", "stderr": ""})
    assert out["total"] == 0
    assert out["passed"] == 0
    assert out["score"] == 0.0