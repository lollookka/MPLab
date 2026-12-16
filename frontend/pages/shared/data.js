// Data layer for the Exercises and Lecturer pages.
// Aligned with Group 6's finalized /api/submissions contract and SQLite schema.
//
// Works in two modes (picked automatically on first call, or forced via window.MPLAB_ENV.demoData):
//   "api"  - backend endpoints exist: requests go directly to /api/...
//   "demo" - endpoints not live yet: exercises & submissions stored in localStorage using the
//            exact same field names as Group 6's schema, with tests executed via /api/execute.
import { api } from "../../js/api.js";
import * as demo from "./demo.js";

export const ENDPOINTS = {
  exercises: "/exercises",                                       // GET list, POST create (G4)
  exercise: (id) => `/exercises/${id}`,                          // GET one, PUT update, DELETE (G4)
  submissions: "/submissions",                                   // GET list, POST submit (G6)
  submission: (id, role) => `/submissions/${id}` + (role ? `?role=${encodeURIComponent(role)}` : ""),
  retest: (id) => `/submissions/${id}/retest`,                   // POST empty body (G6 + G5)
  feedback: (id) => `/submissions/${id}/feedback`,               // PATCH { mark, feedback } (G6)
};

let modePromise = null;

/** "api" or "demo" */
export function dataMode() {
  if (!modePromise) {
    const forced = (window.MPLAB_ENV || {}).demoData;
    if (forced === true) modePromise = Promise.resolve("demo");
    else if (forced === false) modePromise = Promise.resolve("api");
    else {
      modePromise = api.get(ENDPOINTS.exercises).then((res) =>
        res.ok && (Array.isArray(res.data) || Array.isArray(res.data?.exercises)) ? "api" : "demo");
    }
  }
  return modePromise;
}

const list = (data, key) => (Array.isArray(data) ? data : data?.[key] || []);

// ---- exercises (Group 4) -----------------------------------------------------------------------

export async function listExercises() {
  if ((await dataMode()) === "demo") return demo.listExercises();
  const res = await api.get(ENDPOINTS.exercises);
  return { ...res, data: res.ok ? list(res.data, "exercises") : null };
}

export async function getExercise(id) {
  if ((await dataMode()) === "demo") return demo.getExercise(id);
  return api.get(ENDPOINTS.exercise(id));
}

export async function saveExercise(exercise) {
  if ((await dataMode()) === "demo") return demo.saveExercise(exercise);
  return exercise.id ? api.put(ENDPOINTS.exercise(exercise.id), exercise) : api.post(ENDPOINTS.exercises, exercise);
}

export async function deleteExercise(id) {
  if ((await dataMode()) === "demo") return demo.deleteExercise(id);
  return api.del(ENDPOINTS.exercise(id));
}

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
  return api.post(ENDPOINTS.submissions, {
    student_id: sid,
    question_id: qid,
    language,
    source_code,
  });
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
  return api.get(ENDPOINTS.submission(id, role));
}

/**
 * POST /api/submissions/{id}/retest (empty body)
 */
export async function retestSubmission(id, onProgress) {
  if ((await dataMode()) === "demo") return demo.rerunSubmission(id, onProgress);
  return api.post(ENDPOINTS.retest(id));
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
  return api.patch(ENDPOINTS.feedback(id), payload);
}

export { resetDemoData } from "./demo.js";
