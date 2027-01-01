// Small editor + Run box that other pages can embed (exercise page for Group 4, submission
// page for Group 6). Same editor and API client as the playground.
//
// Example:
//   const panel = createCodePanel(host, {
//     language: "java",
//     code: starterCode,
//     submitLabel: "Submit solution",
//     onSubmit: async (code, language) => { ... },
//   });
//   panel.getCode();
import { h } from "./dom.js";
import { createEditor } from "./editor.js";
import { languageById, fileNameFor } from "./languages.js";
import { execute } from "./api.js";
import { statusInfo } from "./status.js";
import { errorSummary, explainResult, linesToHighlight } from "./error-display.js";
import { button, badge, formatMs, toast } from "./ui.js";

export function createCodePanel(host, options = {}) {
  let selectedLanguage = languageById(options.language || "java");
  const showStdin = options.stdin !== false;

  const fileName = h("span.filename", "");
  const editorHost = h("div.editor-host", { style: `min-height:${options.height || 260}px` });
  const stdinBox = h("textarea.input.code-panel-stdin", { rows: 2, placeholder: "Input for the program (optional)", "aria-label": "Input for the program (optional)" });
  const resultLine = h("div.code-panel-result", { "aria-live": "polite" });
  const errorHost = h("div");
  const outputConsole = h("pre.console", { hidden: true, tabindex: "0", "aria-label": "Program output" });

  const runButton = button("Run", { variant: options.onSubmit ? "ghost" : "primary", onClick: () => run() });
  const submitButton = options.onSubmit
    ? button(options.submitLabel || "Submit", { variant: "primary", onClick: () => submit() })
    : null;

  const panel = h("section.card.code-panel", { "aria-label": "Code editor" },
    h("div.card-head", fileName, h("span.muted", selectedLanguage.name), h("span.spacer"),
      h("span.editor-key-hint", "Esc, Tab: leave editor"), runButton, submitButton),
    editorHost,
    showStdin ? stdinBox : null,
    resultLine,
    errorHost,
    outputConsole);
  host.appendChild(panel);

  const editor = createEditor(editorHost, {
    value: options.code ?? selectedLanguage.template,
    mode: selectedLanguage.mode,
    onRun: () => run(),
    onChange: () => {
      editor.clearMarks();
      fileName.textContent = fileNameFor(selectedLanguage, editor.getValue());
      if (options.onChange) options.onChange(editor.getValue());
    },
  });
  fileName.textContent = fileNameFor(selectedLanguage, editor.getValue());
  setTimeout(() => editor.refresh(), 0);

  function setBusy(isBusy) {
    runButton.disabled = isBusy;
    if (submitButton) submitButton.disabled = isBusy;
  }

  /** Shows Group 8's explanation of a failed run and highlights its lines in the editor. */
  function showErrors(result) {
    const { diagnostics, errorOutput } = explainResult(result, selectedLanguage.id);
    // Without error output (e.g. a timeout) the result line above already says everything.
    const summary = errorOutput && errorSummary(result, selectedLanguage.id, { onGoToLine: editor.goTo });
    errorHost.replaceChildren(...(summary ? [summary] : []));
    editor.markLines(linesToHighlight(diagnostics, result.status));
  }

  let currentRun = null;

  /** Runs the code. Asking again while it is still running gives back the same run. */
  function run() {
    if (!currentRun) currentRun = startRun().finally(() => { currentRun = null; });
    return currentRun;
  }

  async function startRun() {
    setBusy(true);
    editor.clearMarks();
    errorHost.replaceChildren();
    resultLine.replaceChildren(badge("Running", "running"));
    const result = await execute({ language: selectedLanguage.id, source_code: editor.getValue(), stdin: stdinBox.value });
    setBusy(false);

    const { label, tone } = statusInfo(result.status);
    resultLine.replaceChildren(badge(label, tone), " ",
      h("span.muted", [result.message, result.round_trip_ms ? formatMs(result.round_trip_ms) : ""].filter(Boolean).join(" · ")));
    const consoleText = [result.stdout, result.stderr].filter(Boolean).join("\n");
    outputConsole.hidden = !consoleText;
    outputConsole.textContent = consoleText;
    outputConsole.classList.toggle("stderr", result.status !== "success" && !!result.stderr);
    showErrors(result);
    return result;
  }

  async function submit() {
    setBusy(true);
    try {
      await options.onSubmit(editor.getValue(), selectedLanguage.id);
    } catch (error) {
      toast("Could not submit: " + (error && error.message ? error.message : error), "bad");
    } finally {
      setBusy(false);
    }
  }

  return {
    run,
    showErrors,
    goToLine: (line, column) => editor.goTo(line, column),
    getCode: () => editor.getValue(),
    setCode: (code) => editor.setValue(code),
    getStdin: () => stdinBox.value,
    setStdin: (stdinText) => { stdinBox.value = stdinText; },
    setLanguage(languageId) {
      selectedLanguage = languageById(languageId);
      editor.setMode(selectedLanguage.mode);
      panel.querySelector(".card-head .muted").textContent = selectedLanguage.name;
      fileName.textContent = fileNameFor(selectedLanguage, editor.getValue());
    },
    destroy: () => panel.remove(),
  };
}
