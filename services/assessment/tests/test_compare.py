from services.assessment.compare import normalize_output, outputs_match


def test_normalize_line_endings():
    assert normalize_output("a\r\nb\rc") == "a\nb\nc"


def test_outputs_match_after_normalization():
    assert outputs_match("hi\r\n", "hi\n")
    assert not outputs_match("hi", "bye")


def test_outputs_do_not_trim_whitespace():
    assert not outputs_match("hi \n", "hi\n")


def test_trailing_newline_on_actual_only():
    assert outputs_match("15\n", "15")
    assert outputs_match("15\n\n", "15")


def test_trailing_newline_on_expected_only():
    assert outputs_match("15", "15\n")