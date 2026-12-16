// Runtime configuration for the MPLab web interface.
// API address precedence: ?api=... in the URL, then env.js (window.MPLAB_ENV), then window.MPLAB_API_BASE, otherwise "/api".
const params = new URLSearchParams(location.search);
const env = window.MPLAB_ENV || {};

export const config = {
  apiBase: (params.get("api") || env.apiBase || window.MPLAB_API_BASE || "/api").replace(/\/$/, ""),
  buildTag: env.buildTag || "dev build",
  requestTimeoutMs: env.requestTimeoutMs || 65000,
  healthPollMs: 15000,
  maxSourceBytes: 64 * 1024,
};
