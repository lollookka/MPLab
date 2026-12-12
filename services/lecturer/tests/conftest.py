"""pytest setup for the lecturer question tests.

Puts the repository root on sys.path so tests can import
``services.lecturer.<module>`` however pytest is launched.
"""

import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from services.lecturer.question_storage import QuestionStorage  # noqa: E402


@pytest.fixture
def storage(tmp_path):
    """A QuestionStorage backed by a fresh temporary SQLite file."""
    return QuestionStorage(str(tmp_path / "questions.db"))
