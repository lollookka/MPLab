// Demo mode for the Exercises and Lecturer pages, used until the backends from Groups 4-6 exist.
// Questions and submissions are saved in this browser (localStorage) using the exact field names
// agreed with Group 4 (/api/questions) and Group 6 (/api/submissions). Test cases are executed via
// /api/execute so results are real wherever the language module is integrated.
import { store } from "../../js/dom.js";
import { execute } from "../../js/api.js";

const QUESTIONS_KEY = "demo.questions";
const SUBMISSIONS_KEY = "demo.submissions";

// ---- starter questions (Group 4 schema) --------------------------------------------------------

const SEED = [
  {
    id: 1,
    title: "Sum of two numbers",
    language: "java",
    max_mark: 10,
    is_archived: false,
    description: "Read two whole numbers from standard input (on one line, separated by a space) and print their sum.\n\nExample: for the input 3 4 the program prints 7.",
    test_cases: [
      { id: 1, stdin: "3 4", expected_stdout: "7", is_hidden: false, sort_order: 1 },
      { id: 2, stdin: "10 -2", expected_stdout: "8", is_hidden: false, sort_order: 2 },
      { id: 3, stdin: "1000000 2000000", expected_stdout: "3000000", is_hidden: true, sort_order: 3 },
    ],
  },
  {
    id: 2,
    title: "Factorial with recursion",
    language: "java",
    max_mark: 10,
    is_archived: false,
    description: "Read a number n (0 <= n <= 20) and print n! using a recursive method.\n\nRemember the base case: 0! = 1.",
    test_cases: [
      { id: 1, stdin: "5", expected_stdout: "120", is_hidden: false, sort_order: 1 },
      { id: 2, stdin: "0", expected_stdout: "1", is_hidden: false, sort_order: 2 },
      { id: 3, stdin: "20", expected_stdout: "2432902008176640000", is_hidden: true, sort_order: 3 },
    ],
  },
  {
    id: 3,
    title: "Count the vowels",
    language: "java",
    max_mark: 10,
    is_archived: false,
    description: "Read one line of text and print how many vowels (a, e, i, o, u) it contains. Upper and lower case both count.",
    test_cases: [
      { id: 1, stdin: "hello world", expected_stdout: "3", is_hidden: false, sort_order: 1 },
      { id: 2, stdin: "MPLab", expected_stdout: "1", is_hidden: false, sort_order: 2 },
      { id: 3, stdin: "Programming Language Paradigms", expected_stdout: "10", is_hidden: true, sort_order: 3 },
    ],
  },
  {
    id: 4,
    title: "FizzBuzz",
    language: "python",
    max_mark: 10,
    is_archived: false,
    description: "Read n and print the numbers from 1 to n, one per line. For multiples of 3 print Fizz, for multiples of 5 print Buzz, and for multiples of both print FizzBuzz.",
    test_cases: [
      { id: 1, stdin: "5", expected_stdout: "1\n2\nFizz\n4\nBuzz", is_hidden: false, sort_order: 1 },
      { id: 2, stdin: "15", expected_stdout: "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz", is_hidden: true, sort_order: 2 },
    ],
  },
  {
    id: 5,
    title: "Reverse a list",
    language: "haskell",
    max_mark: 10,
    is_archived: true,
    description: "Read a line of numbers separated by spaces and print them in reverse order, on one line, separated by spaces. Try writing your own reverse function instead of using the built-in one.",
    test_cases: [
      { id: 1, stdin: "1 2 3", expected_stdout: "3 2 1", is_hidden: false, sort_order: 1 },
      { id: 2, stdin: "42", expected_stdout: "42", is_hidden: true, sort_order: 2 },
    ],
  },
];

// ---- storage -----------------------------------------------------------------------------------

function load(key, fallback) {
  try {
    const raw = store.get(key);
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}

const save = (key, value) => store.set(key, JSON.stringify(value));
const questions = () => load(QUESTIONS_KEY, null) ?? (save(QUESTIONS_KEY, SEED), structuredClone(SEED));
const submissions = () => load(SUBMISSIONS_KEY, []);
const nextId = (items) => items.reduce((max, item) => Math.max(max, item.id), 0) + 1;
const ok = (data) => ({ ok: true, http: 200, data, error: null });
const notFound = (what) => ({ ok: false, http: 404, data: null, error: `${what} not found` });

export function resetDemoData() {
  store.remove(QUESTIONS_KEY);
  store.remove(SUBMISSIONS_KEY);
}

// ---- questions (Group 4 contract) --------------------------------------------------------------

export function listQuestions({ include_archived = false } = {}) {
  const rows = questions()
    .filter((q) => include_archived || !q.is_archived)
    .map(({ test_cases, ...rest }) => {
      const hidden_test_count = (test_cases || []).filter((t) => t.is_hidden).length;
      return { ...rest, test_case_count: (test_cases || []).length, hidden_test_count };
    });
  return ok(rows);
}

export function getQuestion(id, { include_hidden = false } = {}) {
  const found = questions().find((q) => q.id === Number(id));
  if (!found) return notFound("Question");
  const allTests = (found.test_cases || []).slice().sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0));
  const hidden_test_count = allTests.filter((t) => t.is_hidden).length;
  if (include_hidden) {
    return ok({ ...structuredClone(found), test_cases: structuredClone(allTests), hidden_test_count });
  }
  const visible = allTests.filter((t) => !t.is_hidden);
  return ok({ ...structuredClone(found), test_cases: structuredClone(visible), hidden_test_count });
}

export function saveQuestion(question) {
  const errors = [];
  if (!String(question.title ?? "").trim()) {
    errors.push({ field: "title", message: "Title is required." });
  }
  const maxMark = Number(question.max_mark);
  if (!Number.isInteger(maxMark) || maxMark <= 0) {
    errors.push({ field: "max_mark", message: "Max mark must be a positive whole number." });
  }
  if (!Array.isArray(question.test_cases) || !question.test_cases.length) {
    errors.push({ field: "test_cases", message: "Add at least one test case." });
  }
  if (errors.length) {
    return { ok: false, http: 400, data: { errors }, error: errors[0].message };
  }

  const all = questions();
  const cleaned = {
    id: question.id ? Number(question.id) : null,
    title: String(question.title).trim(),
    description: String(question.description ?? "").trim(),
    language: question.language,
    max_mark: maxMark,
    is_archived: Boolean(question.is_archived),
    test_cases: question.test_cases.map((t, i) => ({
      id: t.id ?? (i + 1),
      stdin: String(t.stdin ?? ""),
      expected_stdout: String(t.expected_stdout ?? ""),
      is_hidden: Boolean(t.is_hidden),
      sort_order: i + 1,
    })),
  };
  if (cleaned.id) {
    const i = all.findIndex((q) => q.id === cleaned.id);
    if (i < 0) return notFound("Question");
    cleaned.is_archived = Boolean(all[i].is_archived);
    all[i] = cleaned;
  } else {
    cleaned.id = nextId(all);
    all.push(cleaned);
  }
  save(QUESTIONS_KEY, all);
  return ok(cleaned);
}

export function archiveQuestion(id) {
  const all = questions();
  const q = all.find((item) => item.id === Number(id));
  if (!q) return notFound("Question");
  q.is_archived = true;
  save(QUESTIONS_KEY, all);
  return ok(structuredClone(q));
}

export function unarchiveQuestion(id) {
  const all = questions();
  const q = all.find((item) => item.id === Number(id));
  if (!q) return notFound("Question");
  q.is_archived = false;
  save(QUESTIONS_KEY, all);
  return ok(structuredClone(q));
}

export function deleteQuestion(id) {
  save(QUESTIONS_KEY, questions().filter((q) => q.id !== Number(id)));
  return ok(null);
}

// ---- running test cases ------------------------------------------------------------------------

/** Compare outputs the way most judges do: ignore \r, trailing spaces and blank lines at the end. */
export function sameOutput(actual, expected) {
  const clean = (s) => String(s ?? "").replace(/\r/g, "").split("\n").map((l) => l.trimEnd()).join("\n").trimEnd();
  return clean(actual) === clean(expected);
}

/** Runs every test case (including hidden ones stored in demo DB). Returns rows matching Group 6's schema. */
export async function runTests(question, language, source_code, onProgress) {
  const full = questions().find((q) => q.id === Number(question.id)) || question;
  const tests = (full.test_cases || []).slice().sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0));
  const results = [];
  for (let i = 0; i < tests.length; i++) {
    const test = tests[i];
    const stdinVal = test.stdin ?? "";
    const expectedVal = test.expected_stdout ?? "";
    const run = await execute({ language, source_code, stdin: stdinVal + "\n" });
    const passed = !run.mock && run.status === "success" && sameOutput(run.stdout, expectedVal);
    results.push({
      test_case_id: test.id,
      test_index: i + 1,
      passed,
      execute_status: run.status,
      exit_code: run.exit_code ?? null,
      execution_time_ms: run.execution_time_ms ?? run.round_trip_ms ?? null,
      visible_to_student: !test.is_hidden,
      stdin: stdinVal,
      expected_stdout: expectedVal,
      actual_stdout: run.stdout ?? "",
      stderr: run.stderr ?? "",
      message: run.message ?? "",
      mock: !!run.mock,
    });
    if (onProgress) onProgress(results.length, tests.length);
  }
  return results;
}

function summarize(results, maxMark = 10) {
  const passed = results.filter((r) => r.passed).length;
  const total = results.length;
  const max_mark = Number(maxMark) > 0 ? Number(maxMark) : 10;
  const score = total > 0 ? Math.round((passed / total) * max_mark * 100) / 100 : 0;
  const compileRow = results.find((r) => r.execute_status === "compile_error");
  let overall_status = "not_tested";
  if (total > 0) {
    if (compileRow) overall_status = "compile_error";
    else if (passed === total) overall_status = "passed";
    else if (passed === 0 && results.some((r) => r.execute_status === "timeout")) overall_status = "timeout";
    else if (passed === 0 && results.some((r) => r.execute_status === "runtime_error")) overall_status = "runtime_error";
    else overall_status = passed > 0 ? "partial" : "failed";
  }
  return {
    overall_status,
    passed,
    total,
    max_mark,
    score: compileRow ? 0 : score,
    compile_stderr: compileRow ? compileRow.stderr : "",
  };
}

// ---- submissions (Group 6 SQLite schema) -------------------------------------------------------

export async function submitSolution({ exercise, student_id, language, source_code }, onProgress) {
  const fullQ = questions().find((q) => q.id === Number(exercise.id)) || exercise;
  if (fullQ.is_archived) {
    return { ok: false, http: 400, data: null, error: "This question is archived and no longer accepts submissions." };
  }
  const results = await runTests(fullQ, language, source_code, onProgress);
  const all = submissions();
  const qid = Number(fullQ.id);
  const sid = String(student_id || "Student");
  const attempt_number = all.filter(
    (s) => (s.question_id ?? s.exercise_id) === qid && String(s.student_id ?? s.student ?? "").toLowerCase() === sid.toLowerCase()
  ).length + 1;
  const now = new Date().toISOString();
  const submission = {
    id: nextId(all),
    student_id: sid,
    question_id: qid,
    exercise_title: fullQ.title,
    attempt_number,
    language,
    source_code,
    ...summarize(results, fullQ.max_mark),
    mark: null,
    feedback: "",
    review_status: "not_reviewed",
    submitted_at: now,
    graded_at: now,
    reviewed_at: null,
    results,
  };
  all.push(submission);
  save(SUBMISSIONS_KEY, all);
  return getSubmission(submission.id, { role: "student" });
}

export function listSubmissions({ student_id, question_id, status, latest_only, include_results } = {}) {
  let rows = submissions()
    .filter((s) => !question_id || (s.question_id ?? s.exercise_id) === Number(question_id))
    .filter((s) => !student_id || String(s.student_id ?? s.student ?? "").toLowerCase() === String(student_id).toLowerCase())
    .filter((s) => !status || s.overall_status === status)
    .sort((a, b) => b.id - a.id);

  if (latest_only === true || latest_only === "true") {
    const seen = new Set();
    rows = rows.filter((s) => {
      const key = `${s.question_id ?? s.exercise_id}|${String(s.student_id ?? s.student ?? "").toLowerCase()}`;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    });
  }
  if (include_results === false || include_results === "false") {
    rows = rows.map(({ results, ...rest }) => rest);
  }
  return ok(rows);
}

export function getSubmission(id, { role = "student" } = {}) {
  const found = submissions().find((s) => s.id === Number(id));
  if (!found) return notFound("Submission");
  const copy = structuredClone(found);
  if (role !== "lecturer" && Array.isArray(copy.results)) {
    copy.results = copy.results.map((r) => (r.visible_to_student === false
      ? { ...r, stdin: null, expected_stdout: null, actual_stdout: null }
      : r));
  }
  return ok(copy);
}

export async function rerunSubmission(id, onProgress) {
  const all = submissions();
  const sub = all.find((s) => s.id === Number(id));
  if (!sub) return notFound("Submission");
  const qid = sub.question_id ?? sub.exercise_id;
  const question = questions().find((q) => q.id === qid);
  if (!question) return { ok: false, http: 404, data: null, error: "The question was deleted" };
  sub.results = await runTests(question, sub.language, sub.source_code, onProgress);
  Object.assign(sub, summarize(sub.results, question.max_mark), { graded_at: new Date().toISOString() });
  save(SUBMISSIONS_KEY, all);
  return ok(sub);
}

export function saveFeedback(id, { mark, feedback }) {
  const all = submissions();
  const sub = all.find((s) => s.id === Number(id));
  if (!sub) return notFound("Submission");
  Object.assign(sub, {
    mark: mark ?? null,
    feedback: feedback ?? "",
    review_status: "reviewed",
    reviewed_at: new Date().toISOString(),
  });
  save(SUBMISSIONS_KEY, all);
  return ok(sub);
}
