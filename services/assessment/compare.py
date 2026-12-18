"""Output comparison for automated assessment (Group 5, Phase A)."""


def normalize_output(text: str) -> str:
    """Normalize line endings to LF (agreed with Group 4)."""
    if text is None:
        return ""
    return text.replace("\r\n", "\n").replace("\r", "\n")


def outputs_match(actual_stdout: str, expected_stdout: str) -> bool:
    return normalize_output(actual_stdout) == normalize_output(expected_stdout)