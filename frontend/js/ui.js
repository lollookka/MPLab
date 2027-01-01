// Shared UI helpers for all MPLab pages (ours and Groups 4, 5, 6, 9).
// Please use these instead of making your own buttons/tables, that way everything matches
// and dark mode keeps working. Open #/ui-kit to see them all.
import { h } from "./dom.js";
import { statusInfo } from "./status.js";

export function button(label, { variant = "", onClick, type = "button", disabled = false, title } = {}) {
  const selector = "button.btn" + (variant ? "." + variant : "");
  return h(selector, { type, disabled, title, onclick: onClick }, label);
}

/**
 * Button for the first cell of a clickable table row, so the row can be opened with the keyboard too.
 * `rowId` lets keepFocus() find the button again after the table is redrawn.
 */
export function rowButton(label, { rowId, isSelected = false, onClick }) {
  return h("button.row-button", {
    type: "button",
    dataset: { rowId: String(rowId) },
    "aria-pressed": String(isSelected),
    onclick: onClick,
  }, label);
}

/** Runs redraw() and puts keyboard focus back on the same row, which would otherwise be lost. */
export function keepFocus(host, redraw) {
  const focusedElement = host.contains(document.activeElement) ? document.activeElement : null;
  const focusedRowId = focusedElement?.dataset.rowId;
  redraw();
  if (focusedRowId === undefined) return;
  const sameRow = [...host.querySelectorAll("[data-row-id]")].find((element) => element.dataset.rowId === focusedRowId);
  if (sameRow) sameRow.focus();
}

export function badge(text, tone = "muted") {
  return h("span.badge." + tone, text);
}

/** Coloured badge for an execution status such as "runtime_error". */
export function statusBadge(status) {
  const { label, tone } = statusInfo(status);
  return badge(label, tone);
}

/** Page title, optional subtitle, and buttons on the right. */
export function pageHeader(title, { subtitle, actions = [] } = {}) {
  return h("div.page-head",
    h("div", h("h1.page-title", title), subtitle ? h("p.page-sub", subtitle) : null),
    actions.length ? h("div.page-actions", actions) : null);
}

export function card({ title, actions = [], body = [], className = "" } = {}) {
  return h("section.card.box" + (className ? "." + className : ""),
    title ? h("div.card-head", h("strong", title), h("span.spacer"), actions) : null,
    h("div.box-body", body));
}

/**
 * table({ columns: [{ key, label, align, render }], rows, empty })
 * `render(row)` can return text or a DOM node, e.g. a statusBadge.
 */
export function table({ columns, rows, empty = "Nothing here yet." }) {
  if (!rows || rows.length === 0) return emptyState(empty);
  const headerRow = h("tr", columns.map((column) => h("th", { style: column.align ? `text-align:${column.align}` : null }, column.label)));
  const bodyRows = rows.map((row) =>
    h("tr", columns.map((column) => {
      const cellValue = column.render ? column.render(row) : row[column.key];
      return h("td", { style: column.align ? `text-align:${column.align}` : null }, cellValue ?? "");
    })));
  return h("div.table-wrap", h("table.table", h("thead", headerRow), h("tbody", bodyRows)));
}

export function emptyState(text, hint) {
  return h("div.empty-state", h("p", text), hint ? h("p.muted", hint) : null);
}

export function loading(text = "Loading...") {
  return h("div.loading", { role: "status" }, h("span.spinner", { "aria-hidden": "true" }), text);
}

export function errorBox(text, onRetry) {
  return h("div.error-box", { role: "alert" },
    h("span", text),
    onRetry ? button("Try again", { variant: "ghost", onClick: onRetry }) : null);
}

// ---- forms ------------------------------------------------------------------------------------

let generatedFieldCount = 0;

/**
 * Label + control (+ optional hint). control = an input/select/textarea from below, or an element
 * that contains one (the label then points at the control inside it).
 */
export function field(label, control, hint) {
  const formControlSelector = "input, select, textarea";
  const formControl = control.matches(formControlSelector) ? control : control.querySelector(formControlSelector) || control;
  formControl.id = formControl.id || "f" + ++generatedFieldCount;
  const hintElement = hint ? h("small.muted", { id: formControl.id + "-hint" }, hint) : null;
  if (hintElement) formControl.setAttribute("aria-describedby", hintElement.id);
  return h("div.field", h("label", { for: formControl.id }, label), control, hintElement);
}

export function input(attributes = {}) {
  return h("input.input", { type: "text", ...attributes });
}

export function textarea({ value = "", ...attributes } = {}) {
  const textareaElement = h("textarea.input", { rows: 4, ...attributes });
  textareaElement.value = value; // unlike <input>, a textarea ignores a value attribute
  return textareaElement;
}

/** options: ["a", "b"] or [{ value, label }] */
export function select(options, value, attributes = {}) {
  const selectElement = h("select.input", attributes,
    options.map((option) => (typeof option === "string" ? h("option", { value: option }, option) : h("option", { value: option.value }, option.label))));
  if (value != null) selectElement.value = value;
  return selectElement;
}

// ---- feedback -----------------------------------------------------------------------------------

/** Popup message in the bottom-right corner, goes away after `durationMs`. tone: ok | warn | bad | muted */
export function toast(text, tone = "ok", durationMs = 3500) {
  let toastArea = document.querySelector(".toast-area");
  if (!toastArea) {
    toastArea = h("div.toast-area", { "aria-live": "polite" });
    document.body.appendChild(toastArea);
  }
  const toastElement = h("div.toast." + tone, text);
  toastArea.appendChild(toastElement);
  setTimeout(() => toastElement.remove(), durationMs);
}

/** Yes/no dialog. Resolves true when the user confirms. */
export function confirmDialog({ title, text, confirmLabel = "Confirm", danger = false }) {
  return new Promise((resolve) => {
    const dialog = h("dialog.modal", { "aria-label": title },
      h("h2", title),
      text ? h("p", text) : null,
      h("div.modal-actions",
        button("Cancel", { variant: "ghost", onClick: () => dialog.close("no") }),
        button(confirmLabel, { variant: danger ? "danger" : "primary", onClick: () => dialog.close("yes") })));
    dialog.addEventListener("close", () => {
      resolve(dialog.returnValue === "yes");
      dialog.remove();
    });
    document.body.appendChild(dialog);
    dialog.showModal();
  });
}

/** 1234 -> "1.2 s", 87 -> "87 ms" */
export function formatMs(durationMs) {
  if (durationMs == null) return "";
  return durationMs >= 1000 ? (durationMs / 1000).toFixed(1) + " s" : Math.round(durationMs) + " ms";
}
