// Bits of UI shared by the Exercises and Lecturer pages (aligned with Group 6's schema).
import { h } from "../../js/dom.js";
import { languageById } from "../../js/languages.js";
import { badge, button, table } from "../../js/ui.js";

export function languageBadge(id) {
  if (!id) return h("span.pill.lang-pill", "Any language");
  return h("span.pill.lang-pill", languageById(id).name);
}

export function difficultyBadge(level) {
  const tone = { Easy: "ok", Medium: "warn", Hard: "bad" }[level] || "muted";
  return level ? badge(level, tone) : null;
}

export function formatDate(iso) {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleDateString(undefined, { day: "numeric", month: "short" }) + ", " +
    d.toLocaleTimeString(undefined, { hour: "2-digit", minute: "2-digit", hour12: false });
}

/** Concise verdict badge for a submission (works with both summary rows and full results). */
export function submissionStatusBadge(sub, { short = false } = {}) {
  if (!sub) return badge("Not attempted", "muted");
  const status = sub.overall_status;
  if (status === "compile_error") return badge("Compile error", "warn");
  if (status === "not_tested") return badge("Not tested", "muted");

  const results = sub.results || [];
  const total = sub.total ?? results.length;
  const passed = sub.passed ?? results.filter((r) => r.passed).length;

  if (!total) return badge("Not tested", "muted");
  if (results.some((r) => (r.execute_status ?? r.status) === "compile_error")) return badge("Compile error", "warn");
  if (passed === 0 && (status === "runtime_error" || results.some((r) => (r.execute_status ?? r.status) === "runtime_error"))) {
    return badge("Runtime error", "bad");
  }
  if (passed === 0 && (status === "timeout" || results.some((r) => (r.execute_status ?? r.status) === "timeout"))) {
    return badge("Timeout", "warn");
  }
  const tone = passed > 0 ? "ok" : "bad";
  return badge(short ? `${passed}/${total}` : `${passed}/${total} passed`, tone);
}

/** Inline per-test pills shown under the Latest submission strip ("Test 1 ✓", "Test 5 ✗ timeout"). */
export function testPills(results) {
  return h("div.test-pills", ...(results || []).map((r, i) => {
    const idx = r.test_index ?? (i + 1);
    if (r.passed) return badge(`Test ${idx} ✓`, "ok");
    const st = r.execute_status ?? r.status;
    const reason = st && st !== "success" ? " " + st.replace(/_/g, " ") : "";
    return badge(`Test ${idx} ✗${reason}`, "bad");
  }));
}

/** Yellow strip shown while the pages run on demo data. */
export function demoBanner(onReset) {
  return h("div.demo-banner", { role: "note" },
    h("strong", "Demo data. "),
    "these are only dummy data until the real backend is developed, make sure to remove this ya for " +
    "whichever group that is responsible",
    onReset ? button("Reset demo data", { variant: "ghost", onClick: onReset }) : null);
}

/** One row per test case. Hidden tests only show pass/fail unless showHidden is true (lecturer). */
export function resultsTable(results, { showHidden = false } = {}) {
  const verdict = (r) => {
    const st = r.execute_status ?? r.status;
    if (r.mock) return badge("Mock", "muted");
    if (r.passed) return badge("Pass", "ok");
    if (st === "timeout") return badge("Timeout", "bad");
    if (st === "compile_error") return badge("Compile error", "warn");
    if (st === "runtime_error") return badge("Runtime error", "bad");
    return badge("Fail", "bad");
  };
  const isHidden = (r) => (r.visible_to_student === false || r.visible_to_student === 0 || !!r.hidden);
  const secret = (r) => isHidden(r) && !showHidden;
  const pre = (text, cls = "") => h("pre.cell-pre" + cls, text === "" || text == null ? "(empty)" : String(text));

  return table({
    columns: [
      { key: "n", label: "Test", render: (r) => String(r.test_index ?? r.n) },
      { key: "input", label: "Input", render: (r) => (secret(r) ? h("span.muted", "Hidden test") : pre(r.stdin ?? r.input)) },
      { key: "expected", label: "Expected", render: (r) => (secret(r) ? h("span.muted", "–") : pre(r.expected_stdout ?? r.expected_output)) },
      {
        key: "got", label: "Actual",
        render: (r) => {
          const out = r.actual_stdout ?? r.stdout ?? "";
          const err = r.stderr ?? "";
          if (secret(r) && !err) return h("span.muted", "–");
          return pre(out + (err && !secret(r) ? (out ? "\n" : "") + err : ""), r.passed ? "" : ".bad");
        },
      },
      { key: "verdict", label: "Result", render: (r) => verdict(r) },
    ],
    rows: (results || []).map((r, i) => ({ ...r, n: i + 1 })),
    empty: "This exercise has no test cases yet.",
  });
}
