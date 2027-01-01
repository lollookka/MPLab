// Code editor component. Uses CodeMirror 5 when it loaded from the CDN, otherwise a plain <textarea>
// with the same API, so the platform keeps working on an offline VM.

const EDITOR_LABEL = "Source code. Press Escape, then Tab, to leave the editor.";

let prologDefined = false;

function definePrologMode(CodeMirrorLibrary) {
  if (prologDefined || !CodeMirrorLibrary.defineSimpleMode) return;
  prologDefined = true;
  CodeMirrorLibrary.defineSimpleMode("prolog", {
    start: [
      { regex: /%.*/, token: "comment" },
      { regex: /\/\*/, token: "comment", next: "comment" },
      { regex: /"(?:[^\\"]|\\.)*"/, token: "string" },
      { regex: /'(?:[^\\']|\\.)*'/, token: "string" },
      { regex: /0'.|\d+(?:\.\d+)?/, token: "number" },
      { regex: /:-|-->|\?-|=\.\.|\\\+|->|=:=|=\\=|==|\\==|@<|@>|>=|=<|is\b/, token: "keyword" },
      { regex: /\b(?:true|fail|false|halt|nl|write|writeln|format|findall|member|append|length|initialization)\b/, token: "builtin" },
      { regex: /[A-Z_]\w*/, token: "variable-2" },
      { regex: /[a-z]\w*(?=\()/, token: "def" },
      { regex: /[a-z]\w*/, token: "atom" },
    ],
    comment: [
      { regex: /.*?\*\//, token: "comment", next: "start" },
      { regex: /.*/, token: "comment" },
    ],
    meta: { lineComment: "%" },
  });
}

/**
 * @param {HTMLElement} host
 * @param {{ value?: string, mode?: string, onRun?: () => void, onChange?: () => void,
 *           onCursor?: (line:number, col:number) => void }} options
 */
export function createEditor(host, options = {}) {
  const CodeMirrorLibrary = window.CodeMirror;
  if (CodeMirrorLibrary) {
    definePrologMode(CodeMirrorLibrary);
    const runKeys = () => { if (options.onRun) options.onRun(); };
    const sharedKeys = { "Ctrl-Enter": runKeys, "Cmd-Enter": runKeys, Esc: () => releaseTabKey() };
    const codeMirror = CodeMirrorLibrary(host, {
      value: options.value || "",
      mode: options.mode || "text/x-java",
      theme: "mplab",
      lineNumbers: true,
      indentUnit: 4,
      tabSize: 4,
      indentWithTabs: false,
      matchBrackets: true,
      autoCloseBrackets: true,
      styleActiveLine: true,
      lineWrapping: false,
      viewportMargin: 50,
      screenReaderLabel: EDITOR_LABEL,
      extraKeys: {
        ...sharedKeys,
        Tab: (editorInstance) => (editorInstance.somethingSelected() ? editorInstance.indentSelection("add") : editorInstance.replaceSelection(" ".repeat(editorInstance.getOption("indentUnit")))),
        "Shift-Tab": (editorInstance) => editorInstance.indentSelection("subtract"),
      },
    });
    // Tab indents, so without a way out the keyboard gets stuck in the editor. After Esc, Tab moves
    // on to the next control; it goes back to indenting once the editor is focused again.
    const indentingKeys = codeMirror.getOption("extraKeys");
    const releaseTabKey = () => codeMirror.setOption("extraKeys", { ...sharedKeys, Tab: false, "Shift-Tab": false });
    codeMirror.on("blur", () => codeMirror.setOption("extraKeys", indentingKeys));

    const markedLines = [];
    codeMirror.on("change", () => options.onChange && options.onChange());
    codeMirror.on("cursorActivity", () => {
      const cursor = codeMirror.getCursor();
      if (options.onCursor) options.onCursor(cursor.line + 1, cursor.ch + 1);
    });
    return {
      kind: "codemirror",
      getValue: () => codeMirror.getValue(),
      setValue: (newValue) => { codeMirror.setValue(newValue); codeMirror.clearHistory(); },
      setMode: (mode) => codeMirror.setOption("mode", mode),
      setFontSize: (fontSizePx) => { codeMirror.getWrapperElement().style.fontSize = fontSizePx + "px"; codeMirror.refresh(); },
      focus: () => codeMirror.focus(),
      refresh: () => codeMirror.refresh(),
      markLines(lines) {
        this.clearMarks();
        for (const diagnostic of lines) {
          const lineIndex = diagnostic.line - 1;
          if (lineIndex < 0 || lineIndex >= codeMirror.lineCount()) continue;
          const cssClass = diagnostic.kind === "warning" ? "cm-warning-line" : "cm-error-line";
          codeMirror.addLineClass(lineIndex, "background", cssClass);
          markedLines.push({ idx: lineIndex, cls: cssClass });
        }
      },
      clearMarks() {
        while (markedLines.length) {
          const markedLine = markedLines.pop();
          codeMirror.removeLineClass(markedLine.idx, "background", markedLine.cls);
        }
      },
      goTo(line, column) {
        const position = { line: Math.max(0, line - 1), ch: Math.max(0, (column || 1) - 1) };
        codeMirror.setCursor(position);
        codeMirror.scrollIntoView(position, 80);
        codeMirror.focus();
      },
    };
  }

  // ---------------------------------------------------------------- textarea fallback
  const textArea = document.createElement("textarea");
  textArea.className = "editor-fallback";
  textArea.spellcheck = false;
  textArea.setAttribute("aria-label", EDITOR_LABEL);
  let tabMovesFocus = false; // same Esc-then-Tab rule as above
  textArea.addEventListener("blur", () => { tabMovesFocus = false; });
  textArea.value = options.value || "";
  host.appendChild(textArea);
  textArea.addEventListener("input", () => options.onChange && options.onChange());
  textArea.addEventListener("keydown", (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
      event.preventDefault();
      if (options.onRun) options.onRun();
    } else if (event.key === "Escape") {
      tabMovesFocus = true;
    } else if (event.key === "Tab" && !event.shiftKey && !tabMovesFocus) {
      event.preventDefault();
      const selectionStart = textArea.selectionStart;
      textArea.setRangeText("    ", selectionStart, textArea.selectionEnd, "end");
      if (options.onChange) options.onChange();
    }
  });
  const reportCursor = () => {
    const linesBeforeCursor = textArea.value.slice(0, textArea.selectionStart).split("\n");
    if (options.onCursor) options.onCursor(linesBeforeCursor.length, linesBeforeCursor[linesBeforeCursor.length - 1].length + 1);
  };
  textArea.addEventListener("keyup", reportCursor);
  textArea.addEventListener("click", reportCursor);
  return {
    kind: "textarea",
    getValue: () => textArea.value,
    setValue: (newValue) => { textArea.value = newValue; },
    setMode: () => {},
    setFontSize: (fontSizePx) => { textArea.style.fontSize = fontSizePx + "px"; },
    focus: () => textArea.focus(),
    refresh: () => {},
    markLines: () => {},
    clearMarks: () => {},
    goTo(line) {
      const lines = textArea.value.split("\n");
      const offset = lines.slice(0, Math.max(0, line - 1)).reduce((charactersSoFar, lineText) => charactersSoFar + lineText.length + 1, 0);
      textArea.focus();
      textArea.setSelectionRange(offset, offset + (lines[line - 1] || "").length);
    },
  };
}
