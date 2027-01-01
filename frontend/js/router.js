// Hash router + the list of pages. Other groups add theirs with registerView()
// (frontend/pages/README.md explains how). nav: false = opens by URL but isn't in the menu.
import { h } from "./dom.js";

const registeredViews = new Map();
let currentView = null;
let navElement = null;
let containerElement = null;
let rerenderCurrentView = null;

/**
 * @param {{ id: string, title: string, owner?: string, nav?: boolean,
 *           render: (container: HTMLElement, params: URLSearchParams) => (void | (() => void)) }} view
 *   render may return a cleanup function, called when the user leaves the page.
 */
export function registerView(view) {
  registeredViews.set(view.id, { nav: true, ...view });
  // Page added after startup (e.g. a module that loaded late), so redraw the menu.
  if (navElement) {
    renderNav(navElement);
    if (currentView && currentView.id === view.id) rerenderCurrentView();
  }
}

/** Go to a page from code, e.g. navigate("exercises", { id: 3 }) -> #/exercises?id=3 */
export function navigate(id, params = {}) {
  const queryString = new URLSearchParams(params).toString();
  location.hash = "#/" + id + (queryString ? "?" + queryString : "");
}

export function startRouter({ nav, container, fallback }) {
  navElement = nav;
  containerElement = container;
  renderNav(nav);

  const showViewFromUrl = () => {
    const focusWasInPage = Boolean(currentView) && containerElement.contains(document.activeElement);
    const [requestedViewId, queryString = ""] = location.hash.replace(/^#\/?/, "").split("?");
    const id = registeredViews.has(requestedViewId) ? requestedViewId : fallback;
    if (currentView && currentView.cleanup) {
      try { currentView.cleanup(); } catch (error) { console.error(error); }
    }
    containerElement.innerHTML = "";
    const view = registeredViews.get(id);

    let cleanup = null;
    try {
      cleanup = view.render(containerElement, new URLSearchParams(queryString));
    } catch (error) {
      // Don't let one broken page take the whole site down in the middle of a demo.
      console.error(`[MPLab] The "${view.title}" page crashed:`, error);
      containerElement.replaceChildren(h("div.error-box", { role: "alert" },
        `The ${view.title} page crashed${view.owner ? ` (owned by ${view.owner})` : ""}. ` +
        "Details are in the browser console."));
    }
    currentView = { id, cleanup: typeof cleanup === "function" ? cleanup : null };
    document.title = view.title + " - MPLab";
    // The focused button was just removed with the old page. Without this, keyboard and
    // screen reader users would be sent back to the top of the document.
    if (focusWasInPage && !containerElement.contains(document.activeElement)) containerElement.focus();

    for (const navLink of nav.querySelectorAll("a")) {
      const isActive = navLink.dataset.view === id;
      navLink.classList.toggle("active", isActive);
      if (isActive) navLink.setAttribute("aria-current", "page");
      else navLink.removeAttribute("aria-current");
    }
  };

  rerenderCurrentView = showViewFromUrl;
  window.addEventListener("hashchange", showViewFromUrl);
  showViewFromUrl();
}

function renderNav(nav) {
  nav.innerHTML = "";
  for (const view of registeredViews.values()) {
    if (!view.nav) continue;
    const navLink = document.createElement("a");
    navLink.href = "#/" + view.id;
    navLink.dataset.view = view.id;
    navLink.textContent = view.title;
    nav.appendChild(navLink);
  }
  // Rebuilding the menu loses the active highlight, so put it back.
  if (currentView) {
    const activeLink = nav.querySelector(`a[data-view="${currentView.id}"]`);
    if (activeLink) {
      activeLink.classList.add("active");
      activeLink.setAttribute("aria-current", "page");
    }
  }
}
