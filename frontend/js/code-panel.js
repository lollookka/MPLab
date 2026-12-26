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
import { button, badge, formatMs, toast } from "./ui.js";

export function createCodePanel(host, options = {}) {
  let lang = languageById(options.language || "java");
  const showStdin = options.stdin !== false;

  const fileName = h("span.filename", "");
  const editorHost = h("div.editor-host", { style: `min-height:${options.height || 260}px` });
  const stdinBox = h("textarea.input.code-panel-stdin", { rows: 2, placeholder: "Input for the program (optional)" });
  const resultLine = h("div.code-panel-result", { "aria-live": "polite" });
  const output = h("pre.console", { hidden: true });

  const runBtn = button("Run", { variant: options.onSubmit ? "ghost" : "primary", onClick: () => run() });
  const submitBtn = options.onSubmit
    ? button(options.submitLabel || "Submit", { variant: "primary", onClick: () => submit() })
    : null;

  const panel = h("section.card.code-panel",
    h("div.card-head", fileName, h("span.muted", lang.name), h("span.spacer"), runBtn, submitBtn),
    editorHost,
    showStdin ? stdinBox : null,
    resultLine,
    output);
  host.appendChild(panel);

  const editor = createEditor(editorHost, {
    value: options.code ?? lang.template,
    mode: lang.mode,
    onRun: () => run(),
    onChange: () => { fileName.textContent = fileNameFor(lang, editor.getValue()); },
  });
  fileName.textContent = fileNameFor(lang, editor.getValue());
  setTimeout(() => editor.refresh(), 0);

  function setBusy(busy) {
    runBtn.disabled = busy;
    if (submitBtn) submitBtn.disabled = busy;
  }

  async function run() {
    setBusy(true);
    resultLine.replaceChildren(badge("Running", "running"));
    const result = await execute({ language: lang.id, source_code: editor.getValue(), stdin: stdinBox.value });
    setBusy(false);

    const { label, tone } = statusInfo(result.status);
    resultLine.replaceChildren(badge(label, tone), " ",
      h("span.muted", [result.message, result.round_trip_ms ? formatMs(result.round_trip_ms) : ""].filter(Boolean).join(" · ")));
    const text = [result.stdout, result.stderr].filter(Boolean).join("\n");
    output.hidden = !text;
    output.textContent = text;
    output.classList.toggle("stderr", result.status !== "success" && !!result.stderr);
    return result;
  }

  async function submit() {
    setBusy(true);
    try {
      await options.onSubmit(editor.getValue(), lang.id);
    } catch (err) {
      toast("Could not submit: " + (err && err.message ? err.message : err), "bad");
    } finally {
      setBusy(false);
    }
  }

  return {
    run,
    getCode: () => editor.getValue(),
    setCode: (code) => editor.setValue(code),
    getStdin: () => stdinBox.value,
    setStdin: (text) => { stdinBox.value = text; },
    setLanguage(id) {
      lang = languageById(id);
      editor.setMode(lang.mode);
      panel.querySelector(".card-head .muted").textContent = lang.name;
      fileName.textContent = fileNameFor(lang, editor.getValue());
    },
    destroy: () => panel.remove(),
  };
}
