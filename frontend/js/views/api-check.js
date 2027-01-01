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
  const runButton = button("Run checks", { variant: "primary", onClick: () => runAll() });
  const onlyAvailableCheckbox = h("input", { type: "checkbox", id: "only-available", checked: true });

  const endpointList = h("ul.check-list");
  const tableBody = h("tbody");
  const detailsConsole = h("pre.console.check-details", { hidden: true });

  container.append(
    pageHeader("API check", {
      subtitle: `Backend: ${config.apiBase} - sends small test programs to every language and checks the answers.`,
      actions: [h("label.inline-check", onlyAvailableCheckbox, " Only languages marked available"), runButton],
    }),
    summary,
    h("section.card.box", h("div.card-head", h("strong", "Endpoints")), h("div.box-body", endpointList)),
    h("section.card.box",
      h("div.card-head", h("strong", "Languages"), h("span.spacer"), h("span.muted", "Click a result to see what the server sent back")),
      h("div.table-wrap", h("table.table",
        h("thead", h("tr", ["Language", "Module", "Correct program", "Syntax error", "Runtime error", "Time"].map((columnTitle) => h("th", columnTitle)))),
        tableBody))),
    detailsConsole);

  // draw all ten rows first so the table isn't empty while the checks run
  const languageRows = new Map();
  for (const language of LANGUAGES) {
    const cells = [0, 1, 2].map(() => h("td", h("span.muted", "-")));
    const moduleCell = h("td", h("span.muted", "?"));
    const timeCell = h("td.num", "");
    tableBody.append(h("tr", h("td", h("strong", language.name), h("span.muted", ` (Group ${language.group})`)), moduleCell, cells, timeCell));
    languageRows.set(language.id, { cells, moduleCell, timeCell });
  }

  function showDetails(title, result) {
    detailsConsole.hidden = false;
    detailsConsole.textContent = title + "\n\n" + JSON.stringify(result, null, 2);
    detailsConsole.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }

  function judgeResult(check, result) {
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
    const addEndpointResult = (isOk, text) => endpointList.append(h("li", badge(isOk ? "OK" : "Problem", isOk ? "ok" : "bad"), " ", text));

    const { up: isApiOnline } = await health();
    addEndpointResult(isApiOnline, "GET /languages answers (used for the API status dot)");
    addEndpointResult(Array.isArray(available), Array.isArray(available)
      ? `GET /languages lists ${available.length} languages`
      : "GET /languages is missing or not in the agreed format");

    const unknown = await execute({ language: "cobol", source_code: "x", stdin: "" });
    addEndpointResult(unknown.status === "unsupported_language", `Unknown language gives "${unknown.status}" (expected unsupported_language)`);
  }

  async function runAll() {
    if (running) return;
    running = true;
    runButton.disabled = true;
    let passedCount = 0, failedCount = 0, mockedCount = 0, skippedCount = 0;

    const available = await getLanguages();
    await checkEndpoints(available);
    const languageInfoById = new Map((available || []).map((languageInfo) => [languageInfo.id, languageInfo]));

    for (const language of LANGUAGES) {
      if (cancelled) return;
      const languageRow = languageRows.get(language.id);
      const languageInfo = languageInfoById.get(language.id);
      languageRow.moduleCell.replaceChildren(languageInfo
        ? badge(languageInfo.available ? "available" : "not yet", languageInfo.available ? "ok" : "muted")
        : h("span.muted", "unknown"));

      if (onlyAvailableCheckbox.checked && languageInfo && !languageInfo.available) {
        languageRow.cells.forEach((resultCell) => resultCell.replaceChildren(h("span.muted", "skipped")));
        languageRow.timeCell.textContent = "";
        skippedCount++;
        continue;
      }

      let totalTimeMs = 0;
      const checks = checksFor(language.id);
      for (let checkIndex = 0; checkIndex < checks.length; checkIndex++) {
        const check = checks[checkIndex];
        languageRow.cells[checkIndex].replaceChildren(h("span.spinner", { "aria-label": "running" }));
        const result = await execute({ language: language.id, source_code: check.code, stdin: check.stdin });
        if (cancelled) return;
        totalTimeMs += result.round_trip_ms || 0;

        const verdict = judgeResult(check, result);
        if (verdict.text === "Mock") mockedCount++;
        else if (verdict.text === "Fail") failedCount++;
        else passedCount++;

        const cell = h("button.result-cell", {
          type: "button",
          title: `Expected: ${check.expect.join(" or ")}`,
          onclick: () => showDetails(`${language.name} - ${check.name} (expected ${check.expect.join(" or ")})`, result),
        }, badge(verdict.text, verdict.tone), " ", statusBadge(result.status));
        languageRow.cells[checkIndex].replaceChildren(cell);
      }
      languageRow.timeCell.textContent = formatMs(totalTimeMs);
    }

    summary.textContent = `${passedCount} passed, ${failedCount} failed` +
      (mockedCount ? `, ${mockedCount} answered by a mock` : "") +
      (skippedCount ? `, ${skippedCount} languages skipped (not available yet)` : "") +
      ". Pass* means it worked but the response doesn't fully match the agreed format - open it to see why.";
    running = false;
    runButton.disabled = false;
  }

  return () => { cancelled = true; };
}
