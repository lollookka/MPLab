// Demo mode for the Exercises and Lecturer pages, used until the backends from Groups 4-6 exist.
// Questions and submissions are saved in this browser (localStorage) using the exact field names
// agreed with Group 4 (/api/questions) and Group 6 (/api/submissions). Test cases are executed via
// /api/execute so results are real wherever the language module is integrated.
import { store } from "../../js/dom.js";
import { execute, executeBatch } from "../../js/api.js";

const QUESTIONS_KEY = "demo.questions";
const SUBMISSIONS_KEY = "demo.submissions";

// ---- starter questions (Group 4 schema) --------------------------------------------------------

const STARTER_QUESTIONS = [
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

function loadFromBrowser(key, fallback) {
  try {
    const storedJson = store.get(key);
    return storedJson ? JSON.parse(storedJson) : fallback;
  } catch {
    return fallback;
  }
}

const saveToBrowser = (key, value) => store.set(key, JSON.stringify(value));
const loadQuestions = () => loadFromBrowser(QUESTIONS_KEY, null) ?? (saveToBrowser(QUESTIONS_KEY, STARTER_QUESTIONS), structuredClone(STARTER_QUESTIONS));
const loadSubmissions = () => loadFromBrowser(SUBMISSIONS_KEY, []);
const nextId = (items) => items.reduce((max, item) => Math.max(max, item.id), 0) + 1;
const successResponse = (data) => ({ ok: true, http: 200, data, error: null });
const notFoundResponse = (itemName) => ({ ok: false, http: 404, data: null, error: `${itemName} not found` });

export function resetDemoData() {
  store.remove(QUESTIONS_KEY);
  store.remove(SUBMISSIONS_KEY);
}

// ---- questions (Group 4 contract) --------------------------------------------------------------

export function listQuestions({ include_archived = false } = {}) {
  const rows = loadQuestions()
    .filter((question) => include_archived || !question.is_archived)
    .map(({ test_cases, ...summary }) => {
      const hidden_test_count = (test_cases || []).filter((testCase) => testCase.is_hidden).length;
      return { ...summary, test_case_count: (test_cases || []).length, hidden_test_count };
    });
  return successResponse(rows);
}

export function getQuestion(id, { include_hidden = false } = {}) {
  const match = loadQuestions().find((candidate) => candidate.id === Number(id));
  if (!match) return notFoundResponse("Question");
  const allTests = (match.test_cases || []).slice().sort((testCaseA, testCaseB) => (testCaseA.sort_order ?? 0) - (testCaseB.sort_order ?? 0));
  const hidden_test_count = allTests.filter((testCase) => testCase.is_hidden).length;
  if (include_hidden) {
    return successResponse({ ...structuredClone(match), test_cases: structuredClone(allTests), hidden_test_count });
  }
  const visible = allTests.filter((testCase) => !testCase.is_hidden);
  return successResponse({ ...structuredClone(match), test_cases: structuredClone(visible), hidden_test_count });
}

export function saveQuestion(question) {
  const errors = [];
  if (!String(question.title ?? "").trim()) {
    errors.push({ field: "title", message: "Title is required." });
  }
  if (!String(question.description ?? "").trim()) {
    errors.push({ field: "description", message: "Description is required." });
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

  const allQuestions = loadQuestions();
  const cleaned = {
    id: question.id ? Number(question.id) : null,
    title: String(question.title).trim(),
    description: String(question.description ?? "").trim(),
    language: question.language,
    max_mark: maxMark,
    is_archived: Boolean(question.is_archived),
    test_cases: question.test_cases.map((testCase, index) => ({
      id: testCase.id ?? (index + 1),
      stdin: String(testCase.stdin ?? ""),
      expected_stdout: String(testCase.expected_stdout ?? ""),
      is_hidden: Boolean(testCase.is_hidden),
      sort_order: index + 1,
    })),
  };
  if (cleaned.id) {
    const index = allQuestions.findIndex((storedQuestion) => storedQuestion.id === cleaned.id);
    if (index < 0) return notFoundResponse("Question");
    cleaned.is_archived = Boolean(allQuestions[index].is_archived);
    allQuestions[index] = cleaned;
  } else {
    cleaned.id = nextId(allQuestions);
    allQuestions.push(cleaned);
  }
  saveToBrowser(QUESTIONS_KEY, allQuestions);
  return successResponse(cleaned);
}

export function archiveQuestion(id) {
  const allQuestions = loadQuestions();
  const question = allQuestions.find((candidate) => candidate.id === Number(id));
  if (!question) return notFoundResponse("Question");
  question.is_archived = true;
  saveToBrowser(QUESTIONS_KEY, allQuestions);
  return successResponse(structuredClone(question));
}

export function unarchiveQuestion(id) {
  const allQuestions = loadQuestions();
  const question = allQuestions.find((candidate) => candidate.id === Number(id));
  if (!question) return notFoundResponse("Question");
  question.is_archived = false;
  saveToBrowser(QUESTIONS_KEY, allQuestions);
  return successResponse(structuredClone(question));
}

export function deleteQuestion(id) {
  saveToBrowser(QUESTIONS_KEY, loadQuestions().filter((question) => question.id !== Number(id)));
  return successResponse(null);
}

// ---- running test cases ------------------------------------------------------------------------

/** Compare outputs the way most judges do: ignore \r, trailing spaces and blank lines at the end. */
export function sameOutput(actual, expected) {
  const normalizeOutput = (text) => String(text ?? "").replace(/\r/g, "").split("\n").map((line) => line.trimEnd()).join("\n").trimEnd();
  return normalizeOutput(actual) === normalizeOutput(expected);
}

/** Runs every test case (including hidden ones stored in demo DB). Returns rows matching Group 6's schema. */
export async function runTests(question, language, source_code, onProgress) {
  const fullQuestion = loadQuestions().find((candidate) => candidate.id === Number(question.id)) || question;
  const orderedTestCases = (fullQuestion.test_cases || []).slice().sort((testCaseA, testCaseB) => (testCaseA.sort_order ?? 0) - (testCaseB.sort_order ?? 0));
  const results = [];
  if (!orderedTestCases.length) return results;

  // If the backend has a batch endpoint (our Java module does), compile once and run all the
  // tests in one request. If not, fall back to running them one at a time.
  const inputs = orderedTestCases.map((testCase) => (testCase.stdin ?? "") + "\n");
  const batch = await executeBatch({ language, source_code, inputs });
  const batchResults = batch?.status === "compile_error" ? inputs.map(() => batch)
    : batch?.results.length === inputs.length ? batch.results
    : null;

  for (let testCaseIndex = 0; testCaseIndex < orderedTestCases.length; testCaseIndex++) {
    const testCase = orderedTestCases[testCaseIndex];
    const testInput = testCase.stdin ?? "";
    const expectedOutput = testCase.expected_stdout ?? "";
    const executionResult = batchResults
      ? batchResults[testCaseIndex]
      : await execute({ language, source_code, stdin: inputs[testCaseIndex] });
    const passed = !executionResult.mock && executionResult.status === "success" && sameOutput(executionResult.stdout, expectedOutput);
    results.push({
      test_case_id: testCase.id,
      test_index: testCaseIndex + 1,
      passed,
      execute_status: executionResult.status,
      exit_code: executionResult.exit_code ?? null,
      execution_time_ms: executionResult.execution_time_ms ?? executionResult.round_trip_ms ?? null,
      visible_to_student: !testCase.is_hidden,
      stdin: testInput,
      expected_stdout: expectedOutput,
      actual_stdout: executionResult.stdout ?? "",
      stderr: executionResult.stderr ?? "",
      message: executionResult.message ?? "",
      mock: !!executionResult.mock,
    });
    if (onProgress) onProgress(results.length, orderedTestCases.length);
  }
  return results;
}

function summarize(results, maxMark = 10) {
  const passed = results.filter((result) => result.passed).length;
  const total = results.length;
  const max_mark = Number(maxMark) > 0 ? Number(maxMark) : 10;
  const score = total > 0 ? Math.round((passed / total) * max_mark * 100) / 100 : 0;
  const compileErrorResult = results.find((result) => result.execute_status === "compile_error");
  let overall_status = "not_tested";
  if (total > 0) {
    if (compileErrorResult) overall_status = "compile_error";
    else overall_status = "graded"; // same three values as Group 6's schema.sql
  }
  return {
    overall_status,
    passed,
    total,
    max_mark,
    score: compileErrorResult ? 0 : score,
    compile_stderr: compileErrorResult ? compileErrorResult.stderr : "",
  };
}

// ---- submissions (Group 6 SQLite schema) -------------------------------------------------------

export async function submitSolution({ exercise, student_id, language, source_code }, onProgress) {
  const fullQuestion = loadQuestions().find((candidate) => candidate.id === Number(exercise.id)) || exercise;
  if (fullQuestion.is_archived) {
    return { ok: false, http: 400, data: null, error: "This question is archived and no longer accepts submissions." };
  }
  const results = await runTests(fullQuestion, language, source_code, onProgress);
  const allSubmissions = loadSubmissions();
  const questionId = Number(fullQuestion.id);
  const studentId = String(student_id || "Student");
  const attempt_number = allSubmissions.filter(
    (storedSubmission) => (storedSubmission.question_id ?? storedSubmission.exercise_id) === questionId && String(storedSubmission.student_id ?? storedSubmission.student ?? "").toLowerCase() === studentId.toLowerCase()
  ).length + 1;
  const submittedAt = new Date().toISOString();
  const submission = {
    id: nextId(allSubmissions),
    student_id: studentId,
    question_id: questionId,
    exercise_title: fullQuestion.title,
    attempt_number,
    language,
    source_code,
    ...summarize(results, fullQuestion.max_mark),
    mark: null,
    feedback: "",
    review_status: "not_reviewed",
    submitted_at: submittedAt,
    graded_at: submittedAt,
    reviewed_at: null,
    results,
  };
  allSubmissions.push(submission);
  saveToBrowser(SUBMISSIONS_KEY, allSubmissions);
  return getSubmission(submission.id, { role: "student" });
}

export function listSubmissions({ student_id, question_id, status, latest_only, include_results } = {}) {
  let rows = loadSubmissions()
    .filter((submission) => !question_id || (submission.question_id ?? submission.exercise_id) === Number(question_id))
    .filter((submission) => !student_id || String(submission.student_id ?? submission.student ?? "").toLowerCase() === String(student_id).toLowerCase())
    .filter((submission) => !status || submission.overall_status === status)
    .sort((submissionA, submissionB) => submissionB.id - submissionA.id);

  if (latest_only === true || latest_only === "true") {
    const seenKeys = new Set();
    rows = rows.filter((submission) => {
      const key = `${submission.question_id ?? submission.exercise_id}|${String(submission.student_id ?? submission.student ?? "").toLowerCase()}`;
      if (seenKeys.has(key)) return false;
      seenKeys.add(key);
      return true;
    });
  }
  if (include_results === false || include_results === "false") {
    rows = rows.map(({ results, ...summary }) => summary);
  }
  return successResponse(rows);
}

export function getSubmission(id, { role = "student" } = {}) {
  const match = loadSubmissions().find((candidate) => candidate.id === Number(id));
  if (!match) return notFoundResponse("Submission");
  const visibleSubmission = structuredClone(match);
  if (role !== "lecturer" && Array.isArray(visibleSubmission.results)) {
    visibleSubmission.results = visibleSubmission.results.map((result) => (result.visible_to_student === false
      ? { ...result, stdin: null, expected_stdout: null, actual_stdout: null, stderr: "" }
      : result));
  }
  return successResponse(visibleSubmission);
}

export async function rerunSubmission(id, onProgress) {
  const allSubmissions = loadSubmissions();
  const submission = allSubmissions.find((candidate) => candidate.id === Number(id));
  if (!submission) return notFoundResponse("Submission");
  const questionId = submission.question_id ?? submission.exercise_id;
  const question = loadQuestions().find((candidate) => candidate.id === questionId);
  if (!question) return { ok: false, http: 404, data: null, error: "The question was deleted" };
  submission.results = await runTests(question, submission.language, submission.source_code, onProgress);
  Object.assign(submission, summarize(submission.results, question.max_mark), { graded_at: new Date().toISOString() });
  saveToBrowser(SUBMISSIONS_KEY, allSubmissions);
  return successResponse(submission);
}

export function saveFeedback(id, { mark, feedback }) {
  const allSubmissions = loadSubmissions();
  const submission = allSubmissions.find((candidate) => candidate.id === Number(id));
  if (!submission) return notFoundResponse("Submission");
  Object.assign(submission, {
    mark: mark ?? null,
    feedback: feedback ?? "",
    review_status: "reviewed",
    reviewed_at: new Date().toISOString(),
  });
  saveToBrowser(SUBMISSIONS_KEY, allSubmissions);
  return successResponse(submission);
}
