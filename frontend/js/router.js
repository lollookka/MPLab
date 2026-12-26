// Hash router + the list of pages. Other groups add theirs with registerView()
// (frontend/pages/README.md explains how). nav: false = opens by URL but isn't in the menu.
import { h } from "./dom.js";

const views = new Map();
let current = null;
let navEl = null;
let containerEl = null;
let rerender = null;

/**
 * @param {{ id: string, title: string, owner?: string, nav?: boolean,
 *           render: (container: HTMLElement, params: URLSearchParams) => (void | (() => void)) }} view
 *   render may return a cleanup function, called when the user leaves the page.
 */
export function registerView(view) {
  views.set(view.id, { nav: true, ...view });
  // Page added after startup (e.g. a module that loaded late), so redraw the menu.
  if (navEl) {
    renderNav(navEl);
    if (current && current.id === view.id) rerender();
  }
}

/** Go to a page from code, e.g. navigate("exercises", { id: 3 }) -> #/exercises?id=3 */
export function navigate(id, params = {}) {
  const query = new URLSearchParams(params).toString();
  location.hash = "#/" + id + (query ? "?" + query : "");
}

export function startRouter({ nav, container, fallback }) {
  navEl = nav;
  containerEl = container;
  renderNav(nav);

  const go = () => {
    const [path, query = ""] = location.hash.replace(/^#\/?/, "").split("?");
    const id = views.has(path) ? path : fallback;
    if (current && current.cleanup) {
      try { current.cleanup(); } catch (err) { console.error(err); }
    }
    containerEl.innerHTML = "";
    const view = views.get(id);

    let cleanup = null;
    try {
      cleanup = view.render(containerEl, new URLSearchParams(query));
    } catch (err) {
      // Don't let one broken page take the whole site down in the middle of a demo.
      console.error(`[MPLab] The "${view.title}" page crashed:`, err);
      containerEl.replaceChildren(h("div.error-box", { role: "alert" },
        `The ${view.title} page crashed${view.owner ? ` (owned by ${view.owner})` : ""}. ` +
        "Details are in the browser console."));
    }
    current = { id, cleanup: typeof cleanup === "function" ? cleanup : null };
    document.title = view.title + " - MPLab";

    for (const a of nav.querySelectorAll("a")) {
      const active = a.dataset.view === id;
      a.classList.toggle("active", active);
      if (active) a.setAttribute("aria-current", "page");
      else a.removeAttribute("aria-current");
    }
  };

  rerender = go;
  window.addEventListener("hashchange", go);
  go();
}

function renderNav(nav) {
  nav.innerHTML = "";
  for (const v of views.values()) {
    if (!v.nav) continue;
    const a = document.createElement("a");
    a.href = "#/" + v.id;
    a.dataset.view = v.id;
    a.textContent = v.title;
    nav.appendChild(a);
  }
  // Rebuilding the menu loses the active highlight, so put it back.
  if (current) {
    const active = nav.querySelector(`a[data-view="${current.id}"]`);
    if (active) {
      active.classList.add("active");
      active.setAttribute("aria-current", "page");
    }
  }
}
