// Playground view: language picker, code editor, stdin, run, output/errors/details.
import { PARADIGMS, languageById, fileNameFor } from "../languages.js";
import { createEditor } from "../editor.js";
import { explainResult, linesToHighlight } from "../error-display.js";
import { execute, getLanguages, getExamples } from "../api.js";
import { config } from "../config.js";
import { h, store } from "../dom.js";
import { statusInfo } from "../status.js";

function createResultTab(tabName, label) {
  return h("button.tab", {
    type: "button", role: "tab", id: "result-tab-" + tabName, "aria-controls": "result-panel", dataset: { tab: tabName },
  }, label);
}

export function renderPlayground(container, params) {
  let selectedLanguage = languageById(params.get("lang") || store.get("lang", "java"));
  let languageInfoById = new Map(); // id -> { available, version }
  let examples = [];
  let isRunning = false;
  let lastResult = null;
  let lastExplanation = null; // explainResult() of the last run
  let activeTab = "output";
  let draftSaveTimer = null;

  // ------------------------------------------------------------------ DOM
  // grouped by paradigm, see PARADIGMS in languages.js
  const languageSelect = h("select#lang-select", { "aria-label": "Programming language" },
    PARADIGMS.map((paradigm) => h("optgroup", { label: paradigm.name },
      paradigm.ids.map((languageId) => h("option", { value: languageId }, languageById(languageId).name)))));
  languageSelect.value = selectedLanguage.id;

  const exampleSelect = h("select#example-select", { "aria-label": "Load an example program", hidden: true });
  const resetButton = h("button.btn.ghost", { type: "button", title: "Replace the code with the starter template" }, "Reset");
  const downloadButton = h("button.btn.ghost", { type: "button", title: "Download the source file" }, "Download");
  const fontSelect = h("select", { "aria-label": "Editor font size", title: "Editor font size" },
    [12, 13, 14, 15, 16, 18, 20].map((fontSizePx) => h("option", { value: fontSizePx }, fontSizePx + " px")));
  fontSelect.value = store.get("fontSize", "14");
  const runButton = h("button.btn.primary#run-btn", { type: "button", title: "Run (Ctrl+Enter)" },
    h("span.run-icon", { "aria-hidden": "true" }), h("span.run-label", "Run"));

  const toolbar = h("div.toolbar",
    h("div.toolbar-group", h("label.field-label", { for: "lang-select" }, "Language"), languageSelect),
    h("div.toolbar-group", exampleSelect),
    h("div.toolbar-group", resetButton, downloadButton, fontSelect),
    h("span.spacer"),
    h("kbd.hint", "Ctrl + Enter"),
    runButton);

  const fileName = h("span.filename");
  const languageDetails = h("span.lang-meta");
  const cursorPosition = h("span.cursor-pos", "Ln 1, Col 1");
  const editorHost = h("div.editor-host");
  const exampleNote = h("div.example-note", { hidden: true });
  const editorCard = h("section.card.editor-card", { "aria-label": "Code editor" },
    h("div.card-head", fileName, languageDetails, h("span.spacer"),
      h("span.editor-key-hint", "Esc, Tab: leave editor"), cursorPosition),
    exampleNote,
    editorHost);

  const stdinArea = h("textarea.stdin#stdin", {
    spellcheck: "false", placeholder: "Text typed here is sent to the program's standard input",
    "aria-label": "Program input (stdin)",
  });
  const stdinCard = h("section.card.stdin-card",
    h("div.card-head", h("label", { for: "stdin" }, "Input"), h("span.muted", "stdin")),
    stdinArea);

  const statusBadge = h("span.badge.muted", "Ready");
  const resultMessage = h("span.result-msg", "Write some code and press Run.");
  const resultTimings = h("span.result-meta", { "aria-live": "off" }); // ticks while running, too chatty to announce
  const resultTabs = {
    output: createResultTab("output", "Output"),
    errors: createResultTab("errors", "Errors"),
    details: createResultTab("details", "Details"),
  };
  const outputConsole = h("pre.console", { tabindex: "0" });
  const diagnosticList = h("ul.diag-list");
  const resultPanel = h("div.panel#result-panel", { role: "tabpanel" }, diagnosticList, outputConsole);
  const outputCard = h("section.card.output-card", { "aria-label": "Program output" },
    h("div.result-bar", { "aria-live": "polite" }, statusBadge, resultMessage, h("span.spacer"), resultTimings),
    h("div.tabs", { role: "tablist", "aria-label": "Program result" }, Object.values(resultTabs)),
    resultPanel);

  container.appendChild(h("div.playground", toolbar,
    h("div.workspace", editorCard, h("div.side", stdinCard, outputCard))));

  // ------------------------------------------------------------------ editor
  const editor = createEditor(editorHost, {
    value: loadCode(selectedLanguage),
    mode: selectedLanguage.mode,
    onRun: run,
    onChange: () => {
      editor.clearMarks();
      updateFileName();
      clearTimeout(draftSaveTimer);
      draftSaveTimer = setTimeout(() => store.set("code." + selectedLanguage.id, editor.getValue()), 400);
    },
    onCursor: (line, column) => { cursorPosition.textContent = `Ln ${line}, Col ${column}`; },
  });
  editor.setFontSize(Number(fontSelect.value));
  stdinArea.value = store.get("stdin." + selectedLanguage.id, "");

  // ------------------------------------------------------------------ behaviour
  function loadCode(language) {
    return store.get("code." + language.id, null) ?? language.template;
  }

  function updateFileName() {
    fileName.textContent = fileNameFor(selectedLanguage, editor.getValue());
  }

  function updateLanguageDetails() {
    const languageInfo = languageInfoById.get(selectedLanguage.id);
    languageDetails.innerHTML = "";
    languageDetails.append(selectedLanguage.toolchain);
    if (languageInfo && languageInfo.version) languageDetails.append(" · " + languageInfo.version);
    if (languageInfo && !languageInfo.available) languageDetails.append(h("span.pill.muted", "not integrated yet"));
  }

  async function loadExamples() {
    const requestedLanguageId = selectedLanguage.id;
    examples = await getExamples(requestedLanguageId);
    if (requestedLanguageId !== selectedLanguage.id) return; // user switched language meanwhile
    exampleSelect.innerHTML = "";
    exampleSelect.hidden = examples.length === 0;
    exampleSelect.append(h("option", { value: "" }, `Examples (${examples.length})`));
    examples.forEach((example, index) => exampleSelect.append(h("option", { value: String(index) }, example.title)));
  }

  function switchLanguage(languageId) {
    store.set("code." + selectedLanguage.id, editor.getValue());
    store.set("stdin." + selectedLanguage.id, stdinArea.value);
    selectedLanguage = languageById(languageId);
    store.set("lang", selectedLanguage.id);
    editor.setMode(selectedLanguage.mode);
    editor.setValue(loadCode(selectedLanguage));
    stdinArea.value = store.get("stdin." + selectedLanguage.id, "");
    exampleNote.hidden = true;
    updateFileName();
    updateLanguageDetails();
    loadExamples();
    history.replaceState(null, "", "#/playground?lang=" + selectedLanguage.id);
    // Focus stays on the picker: on Windows every arrow key press changes the language.
  }

  async function run() {
    if (isRunning) return;
    const sourceCode = editor.getValue();
    if (!sourceCode.trim()) {
      showResult({ status: "invalid_request", message: "The editor is empty.", stdout: "", stderr: "" });
      return;
    }
    if (new Blob([sourceCode]).size > config.maxSourceBytes) {
      showResult({ status: "invalid_request", message: `Source is larger than ${config.maxSourceBytes / 1024} KB.`, stdout: "", stderr: "" });
      return;
    }
    isRunning = true;
    store.set("code." + selectedLanguage.id, sourceCode);
    store.set("stdin." + selectedLanguage.id, stdinArea.value);
    runButton.disabled = true;
    runButton.classList.add("busy");
    runButton.querySelector(".run-label").textContent = "Running";
    statusBadge.className = "badge running";
    statusBadge.textContent = "Running";
    resultMessage.textContent = `Compiling and running ${selectedLanguage.name}...`;
    resultTimings.textContent = "";
    editor.clearMarks();
    const startTime = performance.now();
    const elapsedTimer = setInterval(() => {
      resultTimings.textContent = ((performance.now() - startTime) / 1000).toFixed(1) + " s";
    }, 100);
    const languageId = selectedLanguage.id;
    try {
      const result = await execute({ language: languageId, source_code: sourceCode, stdin: stdinArea.value });
      showResult(result, languageId);
    } finally {
      clearInterval(elapsedTimer);
      isRunning = false;
      runButton.disabled = false;
      runButton.classList.remove("busy");
      runButton.querySelector(".run-label").textContent = "Run";
    }
  }

  function showResult(result, language = selectedLanguage.id) {
    lastResult = result;
    lastExplanation = explainResult(result, language);
    const { summary, diagnostics, errorOutput } = lastExplanation;
    const { label, tone } = statusInfo(result.status);
    statusBadge.className = "badge " + tone;
    statusBadge.textContent = label;
    resultMessage.textContent = result.message || summary?.message || "";
    const timings = [];
    if (result.exit_code !== undefined && result.exit_code !== null) timings.push("exit " + result.exit_code);
    if (result.execution_time_ms != null) timings.push("run " + result.execution_time_ms + " ms");
    if (result.compile_time_ms != null) timings.push("compile " + result.compile_time_ms + " ms");
    if (result.round_trip_ms) timings.push("total " + result.round_trip_ms + " ms");
    resultTimings.textContent = timings.join(" · ");

    if (language === selectedLanguage.id) {
      editor.markLines(linesToHighlight(diagnostics, result.status));
    } else {
      editor.clearMarks();
    }
    const hasErrors = Boolean(errorOutput || summary);
    resultTabs.errors.textContent = "Errors" + (hasErrors ? ` (${Math.max(diagnostics.length, 1)})` : "");
    resultTabs.errors.classList.toggle("has-errors", hasErrors && result.status !== "success");

    const shouldShowErrors = result.status !== "success" && (errorOutput || !result.stdout);
    selectTab(shouldShowErrors ? "errors" : "output");
  }

  function selectTab(tabName) {
    activeTab = tabName;
    for (const [key, tabButton] of Object.entries(resultTabs)) {
      tabButton.classList.toggle("active", key === tabName);
      tabButton.setAttribute("aria-selected", String(key === tabName));
      tabButton.tabIndex = key === tabName ? 0 : -1; // arrow keys move between the tabs
    }
    resultPanel.setAttribute("aria-labelledby", resultTabs[tabName].id);
    const result = lastResult;
    diagnosticList.innerHTML = "";
    diagnosticList.hidden = true;
    outputConsole.className = "console";
    if (!result) {
      outputConsole.textContent = "";
      return;
    }
    if (tabName === "output") {
      outputConsole.textContent = result.stdout || "";
      if (!result.stdout) outputConsole.append(h("span.placeholder", "(no output on stdout)"));
      if (result.truncated) outputConsole.append(h("span.placeholder", "\n… output truncated by the server limit"));
    } else if (tabName === "errors") {
      const { summary, diagnostics, errorOutput } = lastExplanation;
      outputConsole.classList.add("stderr");
      if (diagnostics.length) {
        diagnosticList.hidden = false;
        for (const diagnostic of diagnostics.slice(0, 20)) {
          diagnosticList.append(h("li", h("button.diag", { type: "button", onclick: () => editor.goTo(diagnostic.line, diagnostic.column) },
            h("span.diag-line", "Line " + diagnostic.line), h("span.diag-text", diagnostic.text))));
        }
      }
      outputConsole.textContent = errorOutput || (result.status === "success" ? "" : result.message || summary?.message || "");
      if (!outputConsole.textContent) outputConsole.append(h("span.placeholder", "(no errors)"));
    } else {
      const { round_trip_ms, http_status, ...apiFields } = result;
      outputConsole.textContent = JSON.stringify(apiFields, null, 2) + `\n\n// HTTP ${http_status ?? "-"}, round trip ${round_trip_ms ?? "-"} ms`;
    }
  }

  // ------------------------------------------------------------------ events
  languageSelect.addEventListener("change", () => switchLanguage(languageSelect.value));
  exampleSelect.addEventListener("change", () => {
    const example = examples[Number(exampleSelect.value)];
    exampleSelect.value = "";
    if (!example) return;
    editor.setValue(example.source_code);
    exampleNote.hidden = false;
    exampleNote.innerHTML = "";
    exampleNote.append(h("strong", example.title), example.concept ? " — " + example.concept : "");
    updateFileName();
    editor.focus();
  });
  resetButton.addEventListener("click", () => {
    if (editor.getValue() !== selectedLanguage.template && !confirm("Replace your code with the starter template?")) return;
    editor.setValue(selectedLanguage.template);
    store.remove("code." + selectedLanguage.id);
    exampleNote.hidden = true;
    updateFileName();
  });
  downloadButton.addEventListener("click", () => {
    const sourceFile = new Blob([editor.getValue()], { type: "text/plain" });
    const temporaryLink = h("a", { href: URL.createObjectURL(sourceFile), download: fileNameFor(selectedLanguage, editor.getValue()) });
    document.body.appendChild(temporaryLink);
    temporaryLink.click();
    setTimeout(() => { URL.revokeObjectURL(temporaryLink.href); temporaryLink.remove(); }, 0);
  });
  fontSelect.addEventListener("change", () => {
    editor.setFontSize(Number(fontSelect.value));
    store.set("fontSize", fontSelect.value);
  });
  runButton.addEventListener("click", run);
  stdinArea.addEventListener("input", () => store.set("stdin." + selectedLanguage.id, stdinArea.value));
  for (const tabButton of Object.values(resultTabs)) tabButton.addEventListener("click", () => selectTab(tabButton.dataset.tab));
  const tabNames = Object.keys(resultTabs);
  resultTabs.output.parentElement.addEventListener("keydown", (event) => {
    const currentIndex = tabNames.indexOf(activeTab);
    const nextIndex = {
      ArrowRight: (currentIndex + 1) % tabNames.length,
      ArrowLeft: (currentIndex + tabNames.length - 1) % tabNames.length,
      Home: 0,
      End: tabNames.length - 1,
    }[event.key];
    if (nextIndex === undefined) return;
    event.preventDefault();
    selectTab(tabNames[nextIndex]);
    resultTabs[tabNames[nextIndex]].focus();
  });
  const handleRunShortcut = (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter" && !event.defaultPrevented) {
      event.preventDefault();
      run();
    }
  };
  document.addEventListener("keydown", handleRunShortcut);

  // ------------------------------------------------------------------ init
  updateFileName();
  updateLanguageDetails();
  selectTab("output");
  loadExamples();
  getLanguages().then((languageList) => {
    if (!languageList) return;
    languageInfoById = new Map(languageList.map((languageInfo) => [languageInfo.id, languageInfo]));
    for (const option of languageSelect.options) {
      const languageInfo = languageInfoById.get(option.value);
      const languageName = languageById(option.value).name;
      option.textContent = languageInfo && !languageInfo.available ? languageName + " (coming soon)" : languageName;
    }
    updateLanguageDetails();
  });
  setTimeout(() => { editor.refresh(); editor.focus(); }, 0);

  return () => {
    document.removeEventListener("keydown", handleRunShortcut);
    store.set("code." + selectedLanguage.id, editor.getValue());
  };
}
