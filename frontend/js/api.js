// All backend calls go through this file.
// Nothing in here throws: every function resolves with a plain object, so pages don't need try/catch.
import { config } from "./config.js";

// Status values from our API proposal (docs/week1/04-api-proposal.md).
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
  const timer = setTimeout(() => controller.abort(), options.timeoutMs || config.requestTimeoutMs);
  try {
    const res = await fetch(config.apiBase + path, {
      ...options,
      signal: controller.signal,
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    });
    let body = null;
    try {
      body = await res.json();
    } catch {
      body = null; // not JSON, e.g. an nginx error page
    }
    return { ok: res.ok, http: res.status, body };
  } catch (err) {
    const timedOut = err && err.name === "AbortError";
    return {
      ok: false,
      http: 0,
      body: null,
      networkError: timedOut ? "The server did not answer in time" : "Cannot reach the MPLab API at " + config.apiBase,
    };
  } finally {
    clearTimeout(timer);
  }
}

const asText = (v) => (v == null ? "" : typeof v === "string" ? v : JSON.stringify(v));

/**
 * Cleans up a controller response so the rest of the UI can rely on its shape.
 * Anything that's off-spec goes into `contract_warnings` (the API check page lists them).
 */
export function normalizeResult(body) {
  const warnings = [];
  const raw = String(body.status ?? "").trim();
  let status = raw.toLowerCase().replace(/[\s-]+/g, "_");

  if (STATUS_ALIASES[status]) {
    warnings.push(`status "${raw}" is not in the agreed list, treated as "${STATUS_ALIASES[status]}"`);
    status = STATUS_ALIASES[status];
  } else if (status !== raw) {
    warnings.push(`status "${raw}" should be lowercase snake_case ("${status}")`);
  }

  for (const [field, alias] of [["stdout", "output"], ["stderr", "error"], ["exit_code", "exitCode"]]) {
    if (!(field in body)) {
      warnings.push(alias in body ? `uses "${alias}" instead of "${field}"` : `missing field "${field}"`);
    }
  }

  const result = {
    ...body,
    status,
    stdout: asText(body.stdout ?? body.output),
    stderr: asText(body.stderr ?? body.error ?? body.errors),
    exit_code: body.exit_code ?? body.exitCode ?? null,
  };

  if (!STATUSES.includes(status)) {
    warnings.push(`unknown status "${raw}"`);
    result.status = "internal_error";
    result.message = `The server sent a status we don't know: "${raw || "(empty)"}"`;
  }
  if (warnings.length) result.contract_warnings = warnings;
  return result;
}

/** POST /execute  ->  { status, stdout, stderr, exit_code, ... } */
export async function execute({ language, source_code, stdin }) {
  const started = performance.now();
  const r = await request("/execute", {
    method: "POST",
    body: JSON.stringify({ language, source_code, stdin }),
  });
  const roundTripMs = Math.round(performance.now() - started);

  if (r.body && typeof r.body === "object" && ("status" in r.body || "stdout" in r.body || "output" in r.body)) {
    return { ...normalizeResult(r.body), round_trip_ms: roundTripMs, http_status: r.http };
  }
  return {
    status: r.networkError ? "network_error" : "internal_error",
    stdout: "",
    stderr: "",
    exit_code: null,
    message: r.networkError || `Unexpected response from server (HTTP ${r.http})`,
    round_trip_ms: roundTripMs,
    http_status: r.http,
  };
}

/** GET /languages  ->  [{ value, id, name, available, version }], or null if missing. */
export async function getLanguages() {
  const r = await request("/languages", { method: "GET", timeoutMs: 8000 });
  if (!r.ok || !r.body) return null;
  const list = Array.isArray(r.body) ? r.body : r.body.languages;
  if (!Array.isArray(list)) return null;
  return list.map((l) => ({
    ...l,
    id: l.id ?? l.value,
    value: l.value ?? l.id,
    available: Boolean(l.available),
  }));
}

/** GET /examples/{lang}  ->  [{ id, title, concept, source_code }] (empty when none). */
export async function getExamples(language) {
  const r = await request("/examples/" + encodeURIComponent(language), { method: "GET", timeoutMs: 8000 });
  return r.ok && r.body && Array.isArray(r.body.examples) ? r.body.examples : [];
}

/** GET /languages  ->  { up, info } (uses API_SPEC.md §6 GET /api/languages). */
export async function health() {
  const r = await request("/languages", { method: "GET", timeoutMs: 5000 });
  const list = r.ok && r.body
    ? (Array.isArray(r.body) ? r.body : Array.isArray(r.body.languages) ? r.body.languages : null)
    : null;
  return { up: Boolean(list), info: list };
}

// ---- generic helpers for the other groups' endpoints (questions, submissions, results) ----------
// They go through request() too, so timeouts/errors work the same. All return { ok, http, data, error }.

function wrap(r) {
  if (r.networkError) return { ok: false, http: 0, data: null, error: r.networkError };
  const error = r.ok ? null : (r.body && (r.body.message || r.body.error)) || `Request failed (HTTP ${r.http})`;
  return { ok: r.ok, http: r.http, data: r.body, error };
}

export const api = {
  get: async (path) => wrap(await request(path, { method: "GET" })),
  post: async (path, data) => wrap(await request(path, data === undefined
    ? { method: "POST" }
    : { method: "POST", body: JSON.stringify(data) })),
  put: async (path, data) => wrap(await request(path, { method: "PUT", body: JSON.stringify(data ?? {}) })),
  patch: async (path, data) => wrap(await request(path, { method: "PATCH", body: JSON.stringify(data ?? {}) })),
  del: async (path) => wrap(await request(path, { method: "DELETE" })),
};
