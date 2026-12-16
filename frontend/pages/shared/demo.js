// Demo mode for the Exercises and Lecturer pages, used until the backends from Groups 4-6 exist.
// Exercises and submissions are saved in this browser (localStorage). Test cases are run by calling
// the normal /api/execute endpoint once per test, so the results are real wherever the language
// module is real (Java today).
import { store } from "../../js/dom.js";
import { execute } from "../../js/api.js";

const EXERCISES_KEY = "demo.exercises";
const SUBMISSIONS_KEY = "demo.submissions";

// ---- starter exercises -------------------------------------------------------------------------

const SEED = [
  {
    id: 1,
    title: "Sum of two numbers",
    language: "java",
    difficulty: "Easy",
    published: true,
    description: "Read two whole numbers from standard input (on one line, separated by a space) and print their sum.\n\nExample: for the input 3 4 the program prints 7.",
    starter_code: `import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        Scanner in = new Scanner(System.in);
        // read the two numbers and print their sum
    }
}
`,
    test_cases: [
      { id: 1, input: "3 4", expected_output: "7", hidden: false, points: 1 },
      { id: 2, input: "10 -2", expected_output: "8", hidden: false, points: 1 },
      { id: 3, input: "1000000 2000000", expected_output: "3000000", hidden: true, points: 1 },
    ],
  },
  {
    id: 2,
    title: "Factorial with recursion",
    language: "java",
    difficulty: "Easy",
    published: true,
    description: "Read a number n (0 ≤ n ≤ 20) and print n! using a recursive method.\n\nRemember the base case: 0! = 1.",
    starter_code: `import java.util.Scanner;

public class Main {
    static long factorial(int n) {
        // write the recursive version here
        return 0;
    }

    public static void main(String[] args) {
        int n = new Scanner(System.in).nextInt();
        System.out.println(factorial(n));
    }
}
`,
    test_cases: [
      { id: 1, input: "5", expected_output: "120", hidden: false, points: 1 },
      { id: 2, input: "0", expected_output: "1", hidden: false, points: 1 },
      { id: 3, input: "20", expected_output: "2432902008176640000", hidden: true, points: 2 },
    ],
  },
  {
    id: 3,
    title: "Count the vowels",
    language: "java",
    difficulty: "Medium",
    published: true,
    description: "Read one line of text and print how many vowels (a, e, i, o, u) it contains. Upper and lower case both count.",
    starter_code: `import java.util.Scanner;

public class Main {
    public static void main(String[] args) {
        String line = new Scanner(System.in).nextLine();
        int count = 0;
        // count the vowels in line
        System.out.println(count);
    }
}
`,
    test_cases: [
      { id: 1, input: "hello world", expected_output: "3", hidden: false, points: 1 },
      { id: 2, input: "MPLab", expected_output: "1", hidden: false, points: 1 },
      { id: 3, input: "Programming Language Paradigms", expected_output: "10", hidden: true, points: 1 },
    ],
  },
  {
    id: 4,
    title: "FizzBuzz",
    language: "python",
    difficulty: "Easy",
    published: true,
    description: "Read n and print the numbers from 1 to n, one per line. For multiples of 3 print Fizz, for multiples of 5 print Buzz, and for multiples of both print FizzBuzz.",
    starter_code: `n = int(input())
for i in range(1, n + 1):
    # print Fizz, Buzz, FizzBuzz or the number
    pass
`,
    test_cases: [
      { id: 1, input: "5", expected_output: "1\n2\nFizz\n4\nBuzz", hidden: false, points: 1 },
      { id: 2, input: "15", expected_output: "1\n2\nFizz\n4\nBuzz\nFizz\n7\n8\nFizz\nBuzz\n11\nFizz\n13\n14\nFizzBuzz", hidden: true, points: 2 },
    ],
  },
  {
    id: 5,
    title: "Reverse a list",
    language: "haskell",
    difficulty: "Medium",
    published: false,
    description: "Read a line of numbers separated by spaces and print them in reverse order, on one line, separated by spaces. Try writing your own reverse function instead of using the built-in one.",
    starter_code: `myReverse :: [a] -> [a]
myReverse [] = []
myReverse (x:xs) = undefined  -- finish this

main :: IO ()
main = do
  line <- getLine
  putStrLn (unwords (myReverse (words line)))
`,
    test_cases: [
      { id: 1, input: "1 2 3", expected_output: "3 2 1", hidden: false, points: 1 },
      { id: 2, input: "42", expected_output: "42", hidden: true, points: 1 },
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
const exercises = () => load(EXERCISES_KEY, null) ?? (save(EXERCISES_KEY, SEED), structuredClone(SEED));
const submissions = () => load(SUBMISSIONS_KEY, []);
const nextId = (items) => items.reduce((max, item) => Math.max(max, item.id), 0) + 1;
const ok = (data) => ({ ok: true, http: 200, data, error: null });
const notFound = (what) => ({ ok: false, http: 404, data: null, error: `${what} not found` });

export function resetDemoData() {
  store.remove(EXERCISES_KEY);
  store.remove(SUBMISSIONS_KEY);
}

// ---- exercises ---------------------------------------------------------------------------------

export function listExercises() {
  return ok(exercises().map(({ test_cases, ...rest }) => ({ ...rest, test_case_count: test_cases.length })));
}

export function getExercise(id) {
  const found = exercises().find((e) => e.id === Number(id));
  return found ? ok(found) : notFound("Exercise");
}

export function saveExercise(exercise) {
  const all = exercises();
  const cleaned = {
    ...exercise,
    test_cases: (exercise.test_cases || []).map((t, i) => ({ ...t, id: i + 1, points: Number(t.points) || 1 })),
  };
  if (cleaned.id) {
    const i = all.findIndex((e) => e.id === cleaned.id);
    if (i < 0) return notFound("Exercise");
    all[i] = cleaned;
  } else {
    cleaned.id = nextId(all);
    all.push(cleaned);
  }
  save(EXERCISES_KEY, all);
  return ok(cleaned);
}

export function deleteExercise(id) {
  save(EXERCISES_KEY, exercises().filter((e) => e.id !== Number(id)));
  return ok(null);
}

// ---- running test cases ------------------------------------------------------------------------

/** Compare outputs the way most judges do: ignore \r, trailing spaces and blank lines at the end. */
export function sameOutput(actual, expected) {
  const clean = (s) => String(s ?? "").replace(/\r/g, "").split("\n").map((l) => l.trimEnd()).join("\n").trimEnd();
  return clean(actual) === clean(expected);
}

/** Runs every test case one after the other. Returns rows matching Group 6's submission_results schema. */
export async function runTests(exercise, language, source_code, onProgress) {
  const results = [];
  const tests = exercise.test_cases || [];
  for (let i = 0; i < tests.length; i++) {
    const test = tests[i];
    const run = await execute({ language, source_code, stdin: test.input + "\n" });
    const passed = !run.mock && run.status === "success" && sameOutput(run.stdout, test.expected_output);
    results.push({
      test_case_id: test.id,
      test_index: i + 1,
      passed,
      execute_status: run.status,
      exit_code: run.exit_code ?? null,
      execution_time_ms: run.execution_time_ms ?? run.round_trip_ms ?? null,
      visible_to_student: !test.hidden,
      stdin: test.input,
      expected_stdout: test.expected_output,
      actual_stdout: run.stdout ?? "",
      stderr: run.stderr ?? "",
      message: run.message ?? "",
      points: Number(test.points) || 1,
      mock: !!run.mock,
    });
    if (onProgress) onProgress(results.length, tests.length);
  }
  return results;
}

function summarize(results) {
  const passed = results.filter((r) => r.passed).length;
  const total = results.length;
  const max_mark = results.reduce((sum, r) => sum + (Number(r.points) || 1), 0);
  const score = results.filter((r) => r.passed).reduce((sum, r) => sum + (Number(r.points) || 1), 0);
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
    score,
    compile_stderr: compileRow ? compileRow.stderr : "",
  };
}

// ---- submissions (Group 6 SQLite schema) -------------------------------------------------------

export async function submitSolution({ exercise, student_id, language, source_code }, onProgress) {
  const results = await runTests(exercise, language, source_code, onProgress);
  const all = submissions();
  const qid = Number(exercise.id);
  const sid = String(student_id || "Student");
  const attempt_number = all.filter(
    (s) => (s.question_id ?? s.exercise_id) === qid && String(s.student_id ?? s.student ?? "").toLowerCase() === sid.toLowerCase()
  ).length + 1;
  const now = new Date().toISOString();
  const submission = {
    id: nextId(all),
    student_id: sid,
    question_id: qid,
    exercise_title: exercise.title,
    attempt_number,
    language,
    source_code,
    ...summarize(results),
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
  return ok(submission);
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
    copy.results = copy.results.map((r) => (r.visible_to_student === false || r.hidden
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
  const exercise = exercises().find((e) => e.id === qid);
  if (!exercise) return { ok: false, http: 404, data: null, error: "The exercise was deleted" };
  sub.results = await runTests(exercise, sub.language, sub.source_code, onProgress);
  Object.assign(sub, summarize(sub.results), { graded_at: new Date().toISOString() });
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
