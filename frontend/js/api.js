// All backend calls go through this file.
// Nothing in here throws: every function resolves with a plain object, so pages don't need try/catch.
import { config } from "./config.js";

// Status values from API_SPEC.md, plus two the pages use themselves (memory limit, invalid request).
export const STATUSES = [
  "success", "compile_error", "runtime_error", "timeout", "memory_limit_exceeded",
  "unsupported_language", "invalid_request", "internal_error",
];

// Spellings other groups might use instead of ours. We map them over but still log a warning,
// otherwise one renamed status could break the UI on integration day.
const STATUS_ALIASES = {
  ok: "success",
  passed: "success",
  compilation_error: "compile_error",
  syntax_error: "compile_error",
  error: "runtime_error",
  time_limit_exceeded: "timeout",
  tle: "timeout",
  memory_limit: "memory_limit_exceeded",
  unsupported: "unsupported_language",
};

async function request(path, options = {}) {
  const controller = new AbortController();
  const timeoutTimer = setTimeout(() => controller.abort(), options.timeoutMs || config.requestTimeoutMs);
  try {
    const httpResponse = await fetch(config.apiBase + path, {
      ...options,
      signal: controller.signal,
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    });
    let body = null;
    try {
      body = await httpResponse.json();
    } catch {
      body = null; // not JSON, e.g. an nginx error page
    }
    return { ok: httpResponse.ok, http: httpResponse.status, body };
  } catch (requestError) {
    const timedOut = requestError && requestError.name === "AbortError";
    return {
      ok: false,
      http: 0,
      body: null,
      networkError: timedOut ? "The server did not answer in time" : "Cannot reach the MPLab API at " + config.apiBase,
    };
  } finally {
    clearTimeout(timeoutTimer);
  }
}

const toText = (value) => (value == null ? "" : typeof value === "string" ? value : JSON.stringify(value));

/**
 * Cleans up a controller response so the rest of the UI can rely on its shape.
 * Anything that's off-spec goes into `contract_warnings` (the API check page lists them).
 */
export function normalizeResult(body) {
  const warnings = [];
  const rawStatus = String(body.status ?? "").trim();
  let status = rawStatus.toLowerCase().replace(/[\s-]+/g, "_");

  if (STATUS_ALIASES[status]) {
    warnings.push(`status "${rawStatus}" is not in the agreed list, treated as "${STATUS_ALIASES[status]}"`);
    status = STATUS_ALIASES[status];
  } else if (status !== rawStatus) {
    warnings.push(`status "${rawStatus}" should be lowercase snake_case ("${status}")`);
  }

  for (const [field, alternativeName] of [["stdout", "output"], ["stderr", "error"], ["exit_code", "exitCode"]]) {
    if (!(field in body)) {
      warnings.push(alternativeName in body ? `uses "${alternativeName}" instead of "${field}"` : `missing field "${field}"`);
    }
  }

  const result = {
    ...body,
    status,
    stdout: toText(body.stdout ?? body.output),
    stderr: toText(body.stderr ?? body.error ?? body.errors),
    exit_code: body.exit_code ?? body.exitCode ?? null,
  };

  if (!STATUSES.includes(status)) {
    warnings.push(`unknown status "${rawStatus}"`);
    result.status = "internal_error";
    result.message = `The server sent a status we don't know: "${rawStatus || "(empty)"}"`;
  }
  if (warnings.length) result.contract_warnings = warnings;
  return result;
}

/** POST /execute  ->  { status, stdout, stderr, exit_code, ... } */
export async function execute({ language, source_code, stdin }) {
  const started = performance.now();
  const response = await request("/execute", {
    method: "POST",
    body: JSON.stringify({ language, source_code, stdin }),
  });
  const roundTripMs = Math.round(performance.now() - started);

  if (response.body && typeof response.body === "object" && ("status" in response.body || "stdout" in response.body || "output" in response.body)) {
    return { ...normalizeResult(response.body), round_trip_ms: roundTripMs, http_status: response.http };
  }
  return {
    status: response.networkError ? "network_error" : "internal_error",
    stdout: "",
    stderr: "",
    exit_code: null,
    message: response.networkError || `Unexpected response from server (HTTP ${response.http})`,
    round_trip_ms: roundTripMs,
    http_status: response.http,
  };
}

/**
 * POST /execute/batch  ->  compile once, run once per input (for test cases).
 * Returns { status, results: [...] }, or null if there's no batch endpoint for this language,
 * in which case the caller just does one execute() per input.
 */
export async function executeBatch({ language, source_code, inputs }) {
  const response = await request("/execute/batch", {
    method: "POST",
    body: JSON.stringify({ language, source_code, inputs }),
  });
  if (!response.ok || !response.body || !Array.isArray(response.body.results)) {
    return null;
  }
  // A compile error comes back as a normal answer with an empty results list.
  if (response.body.status === "compile_error") return { ...normalizeResult(response.body), results: [] };
  return { ...response.body, results: response.body.results.map(normalizeResult) };
}

/** GET /languages  ->  [{ value, id, name, available, version }], or null if missing. */
export async function getLanguages() {
  const response = await request("/languages", { method: "GET", timeoutMs: 8000 });
  if (!response.ok || !response.body) return null;
  const languageList = Array.isArray(response.body) ? response.body : response.body.languages;
  if (!Array.isArray(languageList)) return null;
  return languageList.map((language) => ({
    ...language,
    id: language.id ?? language.value,
    value: language.value ?? language.id,
    available: Boolean(language.available),
  }));
}

/** GET /examples/{lang}  ->  [{ id, title, concept, source_code }] (empty when none). */
export async function getExamples(language) {
  const response = await request("/examples/" + encodeURIComponent(language), { method: "GET", timeoutMs: 8000 });
  return response.ok && response.body && Array.isArray(response.body.examples) ? response.body.examples : [];
}

/** GET /languages  ->  { up, info } (uses API_SPEC.md §6 GET /api/languages). */
export async function health() {
  const response = await request("/languages", { method: "GET", timeoutMs: 5000 });
  const languageList = response.ok && response.body
    ? (Array.isArray(response.body) ? response.body : Array.isArray(response.body.languages) ? response.body.languages : null)
    : null;
  return { up: Boolean(languageList), info: languageList };
}

// ---- generic helpers for the other groups' endpoints (questions, submissions, results) ----------
// They go through request() too, so timeouts/errors work the same. All return { ok, http, data, error }.

function toApiResult(response) {
  if (response.networkError) return { ok: false, http: 0, data: null, error: response.networkError };
  const errorMessage = response.ok ? null : (response.body && (response.body.message || response.body.error)) || `Request failed (HTTP ${response.http})`;
  return { ok: response.ok, http: response.http, data: response.body, error: errorMessage };
}

export const api = {
  get: async (path) => toApiResult(await request(path, { method: "GET" })),
  post: async (path, data) => toApiResult(await request(path, data === undefined
    ? { method: "POST" }
    : { method: "POST", body: JSON.stringify(data) })),
  put: async (path, data) => toApiResult(await request(path, { method: "PUT", body: JSON.stringify(data ?? {}) })),
  patch: async (path, data) => toApiResult(await request(path, { method: "PATCH", body: JSON.stringify(data ?? {}) })),
  del: async (path) => toApiResult(await request(path, { method: "DELETE" })),
};
