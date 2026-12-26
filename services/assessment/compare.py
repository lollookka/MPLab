"""Output comparison for automated assessment (Group 5, Phase A)."""


def normalize_output(text: str) -> str:
    """Normalize line endings to LF (agreed with Group 4)."""
    if text is None:
        return ""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def _strip_trailing_newlines(text: str) -> str:
    """Ignore trailing newlines (e.g. print() adds ``\\n``; lecturer may omit it)."""
    while text.endswith("\n"):
        text = text[:-1]
    return text


def outputs_match(actual_stdout: str, expected_stdout: str) -> bool:
    actual = _strip_trailing_newlines(normalize_output(actual_stdout))
    expected = _strip_trailing_newlines(normalize_output(expected_stdout))
    return actual == expected