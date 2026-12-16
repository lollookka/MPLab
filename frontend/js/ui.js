// Shared UI helpers for all MPLab pages (ours and Groups 4, 5, 6, 9).
// Please use these instead of making your own buttons/tables, that way everything matches
// and dark mode keeps working. Open #/ui-kit to see them all.
import { h } from "./dom.js";
import { statusInfo } from "./status.js";

export function button(label, { variant = "", onClick, type = "button", disabled = false, title } = {}) {
  const cls = "button.btn" + (variant ? "." + variant : "");
  return h(cls, { type, disabled, title, onclick: onClick }, label);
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
  const head = h("tr", columns.map((c) => h("th", { style: c.align ? `text-align:${c.align}` : null }, c.label)));
  const body = rows.map((row) =>
    h("tr", columns.map((c) => {
      const value = c.render ? c.render(row) : row[c.key];
      return h("td", { style: c.align ? `text-align:${c.align}` : null }, value ?? "");
    })));
  return h("div.table-wrap", h("table.table", h("thead", head), h("tbody", body)));
}

export function emptyState(text, hint) {
  return h("div.empty-state", h("p", text), hint ? h("p.muted", hint) : null);
}

export function loading(text = "Loading...") {
  return h("div.loading", h("span.spinner", { "aria-hidden": "true" }), text);
}

export function errorBox(text, onRetry) {
  return h("div.error-box", { role: "alert" },
    h("span", text),
    onRetry ? button("Try again", { variant: "ghost", onClick: onRetry }) : null);
}

// ---- forms ------------------------------------------------------------------------------------

let fieldCount = 0;

/** Label + control (+ optional hint). control = an input/select/textarea from below. */
export function field(label, control, hint) {
  const id = control.id || "f" + ++fieldCount;
  control.id = id;
  return h("div.field", h("label", { for: id }, label), control, hint ? h("small.muted", hint) : null);
}

export function input(attrs = {}) {
  return h("input.input", { type: "text", ...attrs });
}

export function textarea(attrs = {}) {
  return h("textarea.input", { rows: 4, ...attrs });
}

/** options: ["a", "b"] or [{ value, label }] */
export function select(options, value, attrs = {}) {
  const el = h("select.input", attrs,
    options.map((o) => (typeof o === "string" ? h("option", { value: o }, o) : h("option", { value: o.value }, o.label))));
  if (value != null) el.value = value;
  return el;
}

// ---- feedback -----------------------------------------------------------------------------------

/** Popup message in the bottom-right corner, goes away after `ms`. tone: ok | warn | bad | muted */
export function toast(text, tone = "ok", ms = 3500) {
  let area = document.querySelector(".toast-area");
  if (!area) {
    area = h("div.toast-area", { "aria-live": "polite" });
    document.body.appendChild(area);
  }
  const el = h("div.toast." + tone, text);
  area.appendChild(el);
  setTimeout(() => el.remove(), ms);
}

/** Yes/no dialog. Resolves true when the user confirms. */
export function confirmDialog({ title, text, confirmLabel = "Confirm", danger = false }) {
  return new Promise((resolve) => {
    const dialog = h("dialog.modal",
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
export function formatMs(ms) {
  if (ms == null) return "";
  return ms >= 1000 ? (ms / 1000).toFixed(1) + " s" : Math.round(ms) + " ms";
}
