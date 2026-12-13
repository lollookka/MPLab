import { h } from "../dom.js";
import { LANGUAGES } from "../languages.js";

// Temporary fixtures. Replace getProfile with a mapping from Group 9's comparison data.
// The shared catalogue owns names, toolchains and runnable starter programs.
const examples = {
  c: ["Procedural", "Static", "Eager", "int square(int x) { return x * x; }"],
  cpp: ["Multi-paradigm", "Static", "Eager", "int square(int x) { return x * x; }"],
  java: ["Object-oriented", "Static", "Eager", "static int square(int x) { return x * x; }"],
  python: ["Multi-paradigm", "Dynamic", "Eager", "def square(x):\n    return x * x"],
  javascript: ["Multi-paradigm", "Dynamic", "Eager", "const square = x => x * x;"],
  go: ["Imperative", "Static", "Eager", "func square(x int) int { return x * x }"],
  ruby: ["Object-oriented", "Dynamic", "Eager", "def square(x)\n  x * x\nend"],
  php: ["Multi-paradigm", "Dynamic", "Eager", "function square($x) { return $x * $x; }"],
  haskell: ["Purely functional", "Static", "Non-strict (lazy)", "square :: Int -> Int\nsquare x = x * x"],
  prolog: ["Logic", "Dynamic", "Goal-directed search", "square(X, Y) :- Y is X * X."],
};

function getProfile(id) {
  const [paradigm, typing, evaluation, square] = examples[id] || [];
  return { paradigm, typing, evaluation, square };
}

function render(container) {
  const stylesheet = h("link", {
    rel: "stylesheet", href: new URL("../../css/compare.css", import.meta.url).href,
  });
  const picker = (label, initial) => {
    const select = h("select", { "aria-label": label },
      LANGUAGES.map(({ id, name }) => h("option", { value: id }, name)));
    select.value = initial;
    return select;
  };
  const left = picker("First language", "haskell");
  const right = picker("Second language", "python");
  const example = h("select", { "aria-label": "Code example" },
    h("option", { value: "square" }, "Square a number"),
    h("option", { value: "template" }, "Hello world"));
  const differences = h("input", { type: "checkbox" });
  const message = h("div", { role: "status" });
  const results = h("div");
  const code = h("div.cmp-code");
  const snippets = h("section.card", {},
    h("div.cmp-bar", {}, h("h2", "Code examples"), example), code);
  const features = [
    ["Programming style", "paradigm"], ["Type checking", "typing"],
    ["Evaluation", "evaluation"], ["Toolchain", "toolchain"], ["File extension", "ext"],
  ];

  function update() {
    const pair = [left, right].map(select => LANGUAGES.find(lang => lang.id === select.value));
    const invalid = left.value === right.value;
    right.setAttribute("aria-invalid", String(invalid));
    results.replaceChildren();
    code.replaceChildren();
    snippets.hidden = invalid;
    if (invalid) {
      message.textContent = "Choose two different languages to compare.";
      return;
    }
    const profiles = pair.map(lang => ({ ...lang, ...getProfile(lang.id), ext: "." + lang.ext }));
    const rows = features.filter(([, key]) =>
      !differences.checked || profiles[0][key] !== profiles[1][key]);
    const title = profiles.map(p => p.name).join(" vs ");
    message.textContent = title + " · " + rows.length + " of " + features.length + " features";
    results.append(h("table", { "aria-label": title },
      h("thead", {}, h("tr", {}, ["Feature", ...profiles.map(p => p.name)]
        .map(name => h("th", { scope: "col" }, name)))),
      h("tbody", {}, rows.map(([label, key]) => h("tr", {},
        h("th", { scope: "row" }, label),
        profiles.map(p => h("td", p[key] || "Unavailable")))))));
    for (const p of profiles) {
      code.append(h("div", {}, h("strong", p.name),
        h("pre", {}, h("code", p[example.value]?.trim() || "Example unavailable"))));
    }
  }

  function swap() {
    [left.value, right.value] = [right.value, left.value];
    update();
  }

  function reset() {
    left.value = "haskell";
    right.value = "python";
    differences.checked = false;
    example.value = "square";
    update();
  }

  const page = h("div.cmp", { onchange: update },
    h("div.cmp-bar", {}, h("h1", "Compare languages"), h("span.pill", "Sample data")),
    h("section.card", {},
      h("div.cmp-pair", {}, left,
        h("button.btn", { onclick: swap, title: "Swap languages", "aria-label": "Swap languages" }, "⇄"),
        right, h("button.btn.ghost", { onclick: reset }, "Reset")),
      h("div.cmp-bar", {}, message, h("label", {}, differences, " Differences only")),
      results),
    snippets);
  container.append(stylesheet, page);
  update();
}

export const compareView = { id: "compare", title: "Compare", owner: "Group 9", render };
