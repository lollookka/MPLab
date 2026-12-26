// Entry point of the shared MPLab web interface.
import { registerView, startRouter, navigate } from "./router.js";
import { renderPlayground } from "./views/playground.js";
import { renderApiCheck } from "./views/api-check.js";
import { renderUiKit } from "./views/ui-kit.js";
import { compareView } from "./views/compare.js";
import { loadExternalPages } from "./pages.js";
import { health } from "./api.js";
import { config } from "./config.js";
import { store } from "./dom.js";

registerView({ id: "playground", title: "Playground", owner: "Group 3", render: renderPlayground });

// Dev tools. Not in the menu; open by URL (#/api-check, #/ui-kit).
registerView({ id: "api-check", title: "API check", owner: "Group 3", nav: false, render: renderApiCheck });
registerView({ id: "ui-kit", title: "UI kit", owner: "Group 3", nav: false, render: renderUiKit });

// Exercises and Lecturer pages (backed by Groups 4-6 endpoints, demo fallback until live).
loadExternalPages(registerView);

// Group 9's Language Comparison view.
registerView(compareView);

// Expose the registry so other groups can add pages from their own script files without editing app.js.
window.MPLab = { registerView, navigate, config };

startRouter({
  nav: document.getElementById("nav"),
  container: document.getElementById("view"),
  fallback: "playground",
});

const buildTag = document.getElementById("build-tag");
if (buildTag && config.buildTag) buildTag.textContent = config.buildTag;

// ---- theme toggle -------------------------------------------------------------------------------
document.getElementById("theme-toggle").addEventListener("click", () => {
  const root = document.documentElement;
  const isDark = root.dataset.theme
    ? root.dataset.theme === "dark"
    : matchMedia("(prefers-color-scheme: dark)").matches;
  root.dataset.theme = isDark ? "light" : "dark";
  store.set("theme", root.dataset.theme);
});

// ---- API status indicator -----------------------------------------------------------------------
const statusEl = document.getElementById("api-status");
async function pollHealth() {
  const { up, info } = await health();
  statusEl.classList.toggle("up", up);
  statusEl.classList.toggle("down", !up);
  const avail = Array.isArray(info) ? info.filter((l) => l.available).length : null;
  statusEl.title = up
    ? `API online (${config.apiBase})` + (avail !== null ? ` · ${avail}/${info.length} languages available` : "")
    : `API offline - cannot reach ${config.apiBase}`;
  statusEl.querySelector(".label").textContent = up ? "API online" : "API offline";
}
pollHealth();
setInterval(pollHealth, config.healthPollMs);

if (!window.CodeMirror) {
  console.warn("CodeMirror did not load. Using the plain-text editor fallback.");
}
