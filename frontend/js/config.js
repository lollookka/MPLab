// Runtime settings. API address: ?api=... in the URL wins, then env.js, otherwise "/api".
const params = new URLSearchParams(location.search);
const env = window.MPLAB_ENV || {};

export const config = {
  apiBase: (params.get("api") || env.apiBase || window.MPLAB_API_BASE || "/api").replace(/\/$/, ""),
  buildTag: env.buildTag || "dev build",
  requestTimeoutMs: env.requestTimeoutMs || 30000,
  healthPollMs: 15000,
  maxSourceBytes: 64 * 1024,
};
