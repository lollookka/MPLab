// API check page (#/api-check). Hidden from the menu, we use it when integrating with other groups.
// Sends the programs from samples.js to whatever config.apiBase points at and shows, per language,
// whether the responses match our API proposal.
import { h } from "../dom.js";
import { config } from "../config.js";
import { LANGUAGES } from "../languages.js";
import { execute, getLanguages, health } from "../api.js";
import { checksFor } from "../samples.js";
import { badge, button, formatMs, pageHeader, statusBadge } from "../ui.js";

export function renderApiCheck(container) {
  let cancelled = false;
  let running = false;

  const summary = h("p.page-sub", "Press Run checks to start.");
  const runBtn = button("Run checks", { variant: "primary", onClick: () => runAll() });
  const onlyAvailable = h("input", { type: "checkbox", id: "only-available", checked: true });

  const endpointList = h("ul.check-list");
  const tbody = h("tbody");
  const details = h("pre.console.check-details", { hidden: true });

  container.append(
    pageHeader("API check", {
      subtitle: `Backend: ${config.apiBase} - sends small test programs to every language and checks the answers.`,
      actions: [h("label.inline-check", onlyAvailable, " Only languages marked available"), runBtn],
    }),
    summary,
    h("section.card.box", h("div.card-head", h("strong", "Endpoints")), h("div.box-body", endpointList)),
    h("section.card.box",
      h("div.card-head", h("strong", "Languages"), h("span.spacer"), h("span.muted", "Click a result to see what the server sent back")),
      h("div.table-wrap", h("table.table",
        h("thead", h("tr", ["Language", "Module", "Correct program", "Syntax error", "Runtime error", "Time"].map((t) => h("th", t)))),
        tbody))),
    details);

  // draw all ten rows first so the table isn't empty while the checks run
  const rows = new Map();
  for (const lang of LANGUAGES) {
    const cells = [0, 1, 2].map(() => h("td", h("span.muted", "-")));
    const moduleCell = h("td", h("span.muted", "?"));
    const timeCell = h("td.num", "");
    tbody.append(h("tr", h("td", h("strong", lang.name), h("span.muted", ` (Group ${lang.group})`)), moduleCell, cells, timeCell));
    rows.set(lang.id, { cells, moduleCell, timeCell });
  }

  function showDetails(title, result) {
    details.hidden = false;
    details.textContent = title + "\n\n" + JSON.stringify(result, null, 2);
    details.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function judge(check, result) {
    if (result.mock) return { text: "Mock", tone: "muted" };
    const statusOk = check.expect.includes(result.status);
    const outputOk = !check.stdoutIncludes || (result.stdout || "").includes(check.stdoutIncludes);
    if (statusOk && outputOk) {
      return result.contract_warnings ? { text: "Pass*", tone: "warn" } : { text: "Pass", tone: "ok" };
    }
    return { text: "Fail", tone: "bad" };
  }

  async function checkEndpoints(available) {
    endpointList.innerHTML = "";
    const item = (ok, text) => endpointList.append(h("li", badge(ok ? "OK" : "Problem", ok ? "ok" : "bad"), " ", text));

    const { up } = await health();
    item(up, "GET /api/languages answers");
    item(Array.isArray(available), Array.isArray(available)
      ? `GET /languages lists ${available.length} languages`
      : "GET /languages is missing or not in the agreed format");

    const unknown = await execute({ language: "cobol", source_code: "x", stdin: "" });
    item(unknown.status === "unsupported_language", `Unknown language gives "${unknown.status}" (expected unsupported_language)`);
  }

  async function runAll() {
    if (running) return;
    running = true;
    runBtn.disabled = true;
    let passed = 0, failed = 0, mocked = 0, skipped = 0;

    const available = await getLanguages();
    await checkEndpoints(available);
    const info = new Map((available || []).map((l) => [l.value ?? l.id, l]));

    for (const lang of LANGUAGES) {
      if (cancelled) return;
      const row = rows.get(lang.id);
      const meta = info.get(lang.id);
      row.moduleCell.replaceChildren(meta
        ? badge(meta.available ? "available" : "not yet", meta.available ? "ok" : "muted")
        : h("span.muted", "unknown"));

      if (onlyAvailable.checked && meta && !meta.available) {
        row.cells.forEach((c) => c.replaceChildren(h("span.muted", "skipped")));
        row.timeCell.textContent = "";
        skipped++;
        continue;
      }

      let total = 0;
      const checks = checksFor(lang.id);
      for (let i = 0; i < checks.length; i++) {
        const check = checks[i];
        row.cells[i].replaceChildren(h("span.spinner", { "aria-label": "running" }));
        const result = await execute({ language: lang.id, source_code: check.code, stdin: check.stdin });
        if (cancelled) return;
        total += result.round_trip_ms || 0;

        const verdict = judge(check, result);
        if (verdict.text === "Mock") mocked++;
        else if (verdict.text === "Fail") failed++;
        else passed++;

        const cell = h("button.result-cell", {
          type: "button",
          title: `Expected: ${check.expect.join(" or ")}`,
          onclick: () => showDetails(`${lang.name} - ${check.name} (expected ${check.expect.join(" or ")})`, result),
        }, badge(verdict.text, verdict.tone), " ", statusBadge(result.status));
        row.cells[i].replaceChildren(cell);
      }
      row.timeCell.textContent = formatMs(total);
    }

    summary.textContent = `${passed} passed, ${failed} failed` +
      (mocked ? `, ${mocked} answered by a mock` : "") +
      (skipped ? `, ${skipped} languages skipped (not available yet)` : "") +
      ". Pass* means it worked but the response doesn't fully match the agreed format - open it to see why.";
    running = false;
    runBtn.disabled = false;
  }

  return () => { cancelled = true; };
}
