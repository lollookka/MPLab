// Label + colour for each execution status, so every page shows results the same way.
// tone = one of the badge classes in styles.css (ok, warn, bad, muted).

export const STATUS_INFO = {
  success: { label: "Success", tone: "ok" },
  compile_error: { label: "Compilation error", tone: "warn" },
  runtime_error: { label: "Runtime error", tone: "bad" },
  timeout: { label: "Time limit exceeded", tone: "warn" },
  memory_limit_exceeded: { label: "Memory limit exceeded", tone: "warn" },
  unsupported_language: { label: "Language not available", tone: "muted" },
  invalid_request: { label: "Invalid request", tone: "muted" },
  internal_error: { label: "Server error", tone: "bad" },
  network_error: { label: "Server unreachable", tone: "bad" },
};

export function statusInfo(status) {
  return STATUS_INFO[status] || { label: status || "Unknown", tone: "muted" };
}
