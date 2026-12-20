// Data layer for the Exercises and Lecturer pages.
// Aligned with Group 4's /api/questions contract and Group 6's /api/submissions contract.
//
// Works in two modes (picked automatically on first call, or forced via window.MPLAB_ENV.demoData):
//   "api"  - backend endpoints exist: requests go directly to /api/...
//   "demo" - endpoints not live yet: questions & submissions stored in localStorage using the
//            exact same field names as Group 4 & Group 6 schemas, with tests executed via /api/execute.
import { api } from "../../js/api.js";
import * as demo from "./demo.js";

export const ENDPOINTS = {
  questions: "/questions",                                        // GET list, POST create (G4)
  question: (id) => `/questions/${id}`,                           // GET one, PUT update, DELETE (G4)
  archiveQuestion: (id) => `/questions/${id}/archive`,            // POST empty body (G4)
  unarchiveQuestion: (id) => `/questions/${id}/unarchive`,        // POST empty body (G4)
  submissions: "/submissions",                                    // GET list, POST submit (G6)
  submission: (id, role) => `/submissions/${id}` + (role ? `?role=${encodeURIComponent(role)}` : ""),
  retest: (id) => `/submissions/${id}/retest`,                    // POST empty body (G6 + G5)
  feedback: (id) => `/submissions/${id}/feedback`,                // PATCH { mark, feedback } (G6)
};

let modePromise = null;

/** "api" or "demo" */
export function dataMode() {
  if (!modePromise) {
    const forced = (window.MPLAB_ENV || {}).demoData;
    if (forced === true) modePromise = Promise.resolve("demo");
    else if (forced === false) modePromise = Promise.resolve("api");
    else {
      modePromise = api.get(ENDPOINTS.questions).then((res) =>
        res.ok && (Array.isArray(res.data) || Array.isArray(res.data?.questions)) ? "api" : "demo");
    }
  }
  return modePromise;
}

const list = (data, key) => (Array.isArray(data) ? data : data?.[key] || []);

// ---- questions (Group 4 finalized contract) ----------------------------------------------------

/**
 * GET /api/questions[?include_archived=true]
 */
export async function listQuestions({ include_archived = false } = {}) {
  if ((await dataMode()) === "demo") return demo.listQuestions({ include_archived });
  const query = include_archived ? "?include_archived=true" : "";
  const res = await api.get(ENDPOINTS.questions + query);
  return { ...res, data: res.ok ? list(res.data, "questions") : null };
}

/**
 * GET /api/questions/{id}[?include_hidden=true]
 */
export async function getQuestion(id, { include_hidden = false } = {}) {
  if ((await dataMode()) === "demo") return demo.getQuestion(id, { include_hidden });
  const query = include_hidden ? "?include_hidden=true" : "";
  const res = await api.get(ENDPOINTS.question(id) + query);
  return { ...res, data: res.ok ? (res.data?.question ?? res.data) : res.data };
}

/**
 * POST /api/questions (create) or PUT /api/questions/{id} (update)
 * Always sends max_mark and 1-based sort_order on every test case.
 */
export async function saveQuestion(question) {
  const payload = {
    title: String(question.title ?? "").trim(),
    description: String(question.description ?? "").trim(),
    language: question.language,
    max_mark: Number(question.max_mark),
    test_cases: (question.test_cases || []).map((t, i) => ({
      ...(t.id != null ? { id: t.id } : {}),
      stdin: String(t.stdin ?? ""),
      expected_stdout: String(t.expected_stdout ?? ""),
      is_hidden: Boolean(t.is_hidden),
      sort_order: i + 1,
    })),
  };
  if ((await dataMode()) === "demo") {
    return demo.saveQuestion({ ...payload, id: question.id ?? null, is_archived: Boolean(question.is_archived) });
  }
  const res = question.id
    ? await api.put(ENDPOINTS.question(question.id), payload)
    : await api.post(ENDPOINTS.questions, payload);
  return { ...res, data: res.ok ? (res.data?.question ?? res.data) : res.data };
}

/**
 * POST /api/questions/{id}/archive (no request body; returns updated question JSON)
 */
export async function archiveQuestion(id) {
  if ((await dataMode()) === "demo") return demo.archiveQuestion(id);
  const res = await api.post(ENDPOINTS.archiveQuestion(id));
  return { ...res, data: res.ok ? (res.data?.question ?? res.data) : res.data };
}

/**
 * POST /api/questions/{id}/unarchive (no request body; returns updated question JSON)
 */
export async function unarchiveQuestion(id) {
  if ((await dataMode()) === "demo") return demo.unarchiveQuestion(id);
  const res = await api.post(ENDPOINTS.unarchiveQuestion(id));
  return { ...res, data: res.ok ? (res.data?.question ?? res.data) : res.data };
}

/**
 * DELETE /api/questions/{id}
 */
export async function deleteQuestion(id) {
  if ((await dataMode()) === "demo") return demo.deleteQuestion(id);
  return api.del(ENDPOINTS.question(id));
}

// Backwards-compatible aliases
export const listExercises = listQuestions;
export const getExercise = getQuestion;
export const saveExercise = saveQuestion;
export const deleteExercise = deleteQuestion;

// ---- submissions (Group 6 finalized contract) --------------------------------------------------

/**
 * POST /api/submissions
 * Body: { student_id, question_id, language, source_code }
 */
export async function submitSolution({ exercise, student_id, student, language, source_code }, onProgress) {
  const sid = student_id ?? student ?? "Student";
  const qid = Number(exercise.id);
  if ((await dataMode()) === "demo") {
    return demo.submitSolution({ exercise, student_id: sid, language, source_code }, onProgress);
  }
  const res = await api.post(ENDPOINTS.submissions, {
    student_id: sid,
    question_id: qid,
    language,
    source_code,
  });
  return { ...res, data: res.ok ? (res.data?.submission ?? res.data) : res.data };
}

/**
 * GET /api/submissions
 * Optional query params: student_id, question_id, status, latest_only, include_results
 */
export async function listSubmissions(filter = {}) {
  const norm = { ...filter };
  if (norm.student !== undefined && norm.student_id === undefined) {
    norm.student_id = norm.student;
    delete norm.student;
  }
  if (norm.exercise_id !== undefined && norm.question_id === undefined) {
    norm.question_id = norm.exercise_id;
    delete norm.exercise_id;
  }
  if ((await dataMode()) === "demo") return demo.listSubmissions(norm);
  const query = new URLSearchParams(
    Object.entries(norm).filter(([, v]) => v !== "" && v != null)
  ).toString();
  const res = await api.get(ENDPOINTS.submissions + (query ? "?" + query : ""));
  return { ...res, data: res.ok ? list(res.data, "submissions") : null };
}

/**
 * GET /api/submissions/{id}?role=student|lecturer
 */
export async function getSubmission(id, { role = "student" } = {}) {
  if ((await dataMode()) === "demo") return demo.getSubmission(id, { role });
  const res = await api.get(ENDPOINTS.submission(id, role));
  return { ...res, data: res.ok ? (res.data?.submission ?? res.data) : res.data };
}

/**
 * POST /api/submissions/{id}/retest (empty body)
 */
export async function retestSubmission(id, onProgress) {
  if ((await dataMode()) === "demo") return demo.rerunSubmission(id, onProgress);
  const res = await api.post(ENDPOINTS.retest(id));
  return { ...res, data: res.ok ? (res.data?.submission ?? res.data) : res.data };
}

export const rerunSubmission = retestSubmission;

/**
 * PATCH /api/submissions/{id}/feedback
 * Body: { mark, feedback }
 */
export async function saveFeedback(id, { mark, grade, feedback }) {
  const rawMark = mark !== undefined ? mark : grade;
  const numMark = rawMark === "" || rawMark == null ? null : Number(rawMark);
  const payload = {
    mark: Number.isFinite(numMark) ? numMark : null,
    feedback: feedback ?? "",
  };
  if ((await dataMode()) === "demo") return demo.saveFeedback(id, payload);
  const res = await api.patch(ENDPOINTS.feedback(id), payload);
  return { ...res, data: res.ok ? (res.data?.submission ?? res.data) : res.data };
}

export { resetDemoData } from "./demo.js";
