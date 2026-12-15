-- MPLab Student Submissions and Results Management (Group 6)
-- SQLite schema aligned with API_SPEC.md v1.1, Group 4 (questions/test cases),
-- Group 5 (POST /api/assess), and Group 3 (frontend Exercises & Lecturer views).
--
-- Note: SQLite disables foreign key enforcement by default on every new
-- connection. Application code MUST run `PRAGMA foreign_keys = ON;` on each
-- opened connection so ON DELETE CASCADE is enforced.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS submissions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id      TEXT NOT NULL CHECK (length(trim(student_id)) > 0),
    question_id     INTEGER NOT NULL CHECK (question_id > 0),
    attempt_number  INTEGER NOT NULL CHECK (attempt_number >= 1),
    language        TEXT NOT NULL CHECK (language IN (
                        'c', 'cpp', 'java', 'python', 'javascript',
                        'go', 'ruby', 'php', 'haskell', 'prolog'
                    )),
    source_code     TEXT NOT NULL,

    -- Assessment summary populated from Group 5 (POST /api/assess)
    overall_status  TEXT NOT NULL DEFAULT 'not_tested'
                    CHECK (overall_status IN ('not_tested', 'graded', 'compile_error')),
    passed          INTEGER CHECK (passed IS NULL OR passed >= 0),
    total           INTEGER CHECK (total IS NULL OR total > 0),
    max_mark        INTEGER CHECK (max_mark IS NULL OR max_mark > 0),
    score           REAL CHECK (score IS NULL OR score >= 0),
    compile_stderr  TEXT,

    -- Manual lecturer review populated via PATCH /api/submissions/{id}/feedback
    mark            REAL CHECK (mark IS NULL OR mark >= 0),
    feedback        TEXT,
    review_status   TEXT NOT NULL DEFAULT 'not_reviewed'
                    CHECK (review_status IN ('not_reviewed', 'reviewed')),

    submitted_at    TEXT NOT NULL,  -- ISO-8601 UTC timestamp
    graded_at       TEXT,           -- From Group 5 graded_at ("Last run" in lecturer UI)
    reviewed_at     TEXT,           -- Set when lecturer saves feedback/mark

    UNIQUE (student_id, question_id, attempt_number),
    CHECK (passed IS NULL OR total IS NULL OR passed <= total),
    CHECK (mark IS NULL OR max_mark IS NULL OR mark <= max_mark)
);

CREATE TABLE IF NOT EXISTS submission_results (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    submission_id       INTEGER NOT NULL REFERENCES submissions(id) ON DELETE CASCADE,
    test_case_id        INTEGER NOT NULL CHECK (test_case_id > 0),
    test_index          INTEGER NOT NULL CHECK (test_index >= 1),
    passed              INTEGER NOT NULL CHECK (passed IN (0, 1)),
    execute_status      TEXT NOT NULL CHECK (execute_status IN (
                            'success', 'compile_error', 'runtime_error',
                            'timeout', 'unsupported_language', 'internal_error'
                        )),
    exit_code           INTEGER,
    execution_time_ms   INTEGER CHECK (execution_time_ms IS NULL OR execution_time_ms >= 0),
    visible_to_student  INTEGER NOT NULL CHECK (visible_to_student IN (0, 1)),
    stdin               TEXT,
    expected_stdout     TEXT,
    actual_stdout       TEXT,
    stderr              TEXT,
    message             TEXT,

    UNIQUE (submission_id, test_case_id),
    UNIQUE (submission_id, test_index)
);

-- Fast lookups for student attempt history and per-exercise latest badges
CREATE INDEX IF NOT EXISTS idx_submissions_student_question
    ON submissions (student_id, question_id, attempt_number DESC);

-- Fast lookups for lecturer class lists and "Latest attempt only" queries
CREATE INDEX IF NOT EXISTS idx_submissions_question_student
    ON submissions (question_id, student_id, attempt_number DESC);

CREATE INDEX IF NOT EXISTS idx_submissions_question_time
    ON submissions (question_id, submitted_at DESC);

-- Fast ordered retrieval and cascade deletes for per-test-case results
CREATE INDEX IF NOT EXISTS idx_results_submission
    ON submission_results (submission_id, test_index);