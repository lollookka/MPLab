import { h } from "../dom.js";
import {
  compareLanguages, listComparableLanguages, DEFAULT_SELECTION, MIN_LANGUAGES, MAX_LANGUAGES,
} from "./comparison-data.js";

const catalogue = listComparableLanguages();
const list = items => h("ul", {}, items.map(item => h("li", item)));
const text = items => items.join(", ") || "None";

function table(result, heading, rows) {
  return h("div.cmp-scroll", { tabindex: 0, role: "region", "aria-label": heading },
    h("table", { "aria-label": heading },
      h("thead", {}, h("tr", {}, [heading, ...result.languages.map(lang => lang.name)]
        .map(label => h("th", { scope: "col" }, label)))),
      h("tbody", {}, rows.map(([label, cells, different]) =>
        h("tr", { class: different ? "different" : "" },
          h("th", { scope: "row" }, label), cells.map(cell => h("td", {}, cell)))))));
}

function concepts(result, onlyDifferences) {
  const rows = result.concepts.filter(row => !onlyDifferences || !row.same);
  if (!rows.length) return h("p", "All concept labels match. Turn off Differences only to see them.");
  return table(result, "Concept", rows.map(row => [
    row.label, result.languages.map(({ value: id }) => {
      const { value, note } = row.values[id];
      return note ? h("details", {}, h("summary", { title: note }, value), h("p", note)) : value;
    }), !row.same,
  ]));
}

function overview(result) {
  const field = (label, key) => [label, result.overview.map(lang =>
    Array.isArray(lang[key]) ? text(lang[key]) : lang[key])];
  return [
    h("p", "Shared paradigms · " + text(result.paradigms.shared)),
    table(result, "Overview", [
      field("First appeared", "firstAppeared"), field("Designer", "designer"),
      field("Paradigms", "paradigms"), field("Common uses", "useCases"),
      ["Toolchain", result.languages.map(lang => lang.toolchain)],
      ["Strengths", result.prosCons.map(lang => list(lang.strengths))],
      ["Limitations", result.prosCons.map(lang => list(lang.weaknesses))],
    ]),
  ];
}

function ratings(result) {
  return [
    h("p", "Classroom estimates, not benchmarks. A learning curve of 5 means hardest."),
    table(result, "Rating", result.ratings.map(row => [
      row.label, result.languages.map(({ value }) => {
        const score = row.values[value];
        return h("div", {}, h("progress", { value: score, max: 5, "aria-label": row.label }),
          " " + score + "/5");
      }),
    ])),
    h("details.cmp-summary", {}, h("summary", "Comparison summary"), list(result.summary)),
  ];
}

function render(container) {
  const css = h("link", { rel: "stylesheet", href: new URL("../../css/compare.css", import.meta.url).href });
  let selection = [...DEFAULT_SELECTION];
  const choices = h("div.cmp-choices");
  const status = h("span", { role: "status" });
  const output = h("div");
  const differences = h("input", { type: "checkbox", onchange: update });
  const filter = h("label", {}, differences, " Differences only");
  const example = h("select", { "aria-label": "Code example", onchange: update },
    h("option", { value: "hello" }, "Hello world"), h("option", { value: "factorial" }, "Factorial"));
  const code = h("div.cmp-code");
  const snippets = h("section.card", {}, h("div.cmp-bar", {}, h("h2", "Code examples"), example), code);
  const mode = h("select", { "aria-label": "Comparison section", onchange: update },
    ["Concepts", "Overview", "Ratings"].map(name => h("option", {}, name)));

  function update() {
    const result = compareLanguages(selection);
    filter.hidden = mode.value !== "Concepts";
    output.replaceChildren();
    code.replaceChildren();
    snippets.hidden = !result.ok;
    if (!result.ok) {
      status.textContent = result.error;
      return;
    }
    const count = result.concepts.filter(row => !row.same).length;
    status.textContent = count + " of " + result.concepts.length + " concepts differ";
    if (mode.value === "Concepts") output.append(concepts(result, differences.checked));
    else output.append(...(mode.value === "Overview" ? overview(result) : ratings(result)));
    for (const snippet of result.snippets) {
      code.append(h("div", {}, h("strong", snippet.name),
        h("pre", {}, h("code", snippet[example.value].trim()))));
    }
  }

  function refresh(focusIndex) {
    choices.replaceChildren();
    selection.forEach((id, index) => {
      const select = h("select", { "aria-label": "Language " + (index + 1),
        onchange: () => { selection[index] = select.value; refresh(index); } },
        catalogue.map(lang => h("option", {
          value: lang.value, disabled: lang.value !== id && selection.includes(lang.value),
        }, lang.name)));
      select.value = id;
      const remove = selection.length > MIN_LANGUAGES && h("button.btn", {
        "aria-label": "Remove " + select.selectedOptions[0].textContent,
        onclick: () => { selection.splice(index, 1); refresh(Math.min(index, selection.length - 1)); },
      }, "×");
      choices.append(h("div", {}, select, remove));
    });
    add.disabled = selection.length >= MAX_LANGUAGES;
    swap.hidden = selection.length !== 2;
    update();
    if (focusIndex != null) choices.querySelectorAll("select")[focusIndex].focus();
  }

  const add = h("button.btn.primary", { onclick: () => {
    if (selection.length >= MAX_LANGUAGES) return;
    selection.push(catalogue.find(lang => !selection.includes(lang.value)).value);
    refresh(selection.length - 1);
  } }, "+ Add language");
  const swap = h("button.btn", { onclick: () => { selection.reverse(); refresh(); } }, "Swap");
  const reset = h("button.btn", { onclick: () => {
    selection = [...DEFAULT_SELECTION];
    mode.selectedIndex = example.selectedIndex = 0;
    differences.checked = false;
    refresh();
  } }, "Reset");
  container.append(css, h("div.cmp", {},
    h("div.cmp-bar", {}, h("h1", "Compare languages"), h("span", "Select 2–4 languages")),
    h("section.card", {}, choices, h("div.cmp-bar", {}, add, swap, reset, status)),
    h("section.card", {}, h("div.cmp-bar", {}, mode, filter), output), snippets));
  refresh();
}

export const compareView = { id: "compare", title: "Compare", owner: "Group 9", render };
