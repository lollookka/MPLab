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

// The page address already uses the #, so "Skip to content" moves the focus itself
// instead of changing the address (which would send the user back to the playground).
document.querySelector(".skip-link").addEventListener("click", (event) => {
  event.preventDefault();
  document.getElementById("view").focus();
});

const buildTag = document.getElementById("build-tag");
if (buildTag && config.buildTag) buildTag.textContent = config.buildTag;

// ---- theme toggle -------------------------------------------------------------------------------
document.getElementById("theme-toggle").addEventListener("click", () => {
  const rootElement = document.documentElement;
  const isDarkTheme = rootElement.dataset.theme
    ? rootElement.dataset.theme === "dark"
    : matchMedia("(prefers-color-scheme: dark)").matches;
  rootElement.dataset.theme = isDarkTheme ? "light" : "dark";
  store.set("theme", rootElement.dataset.theme);
});

// ---- API status indicator -----------------------------------------------------------------------
const apiStatusElement = document.getElementById("api-status");
async function updateApiStatus() {
  const { up: isApiOnline, info: languageList } = await health();
  apiStatusElement.classList.toggle("up", isApiOnline);
  apiStatusElement.classList.toggle("down", !isApiOnline);
  const availableLanguageCount = Array.isArray(languageList) ? languageList.filter((language) => language.available).length : null;
  apiStatusElement.title = isApiOnline
    ? `API online (${config.apiBase})` + (availableLanguageCount !== null ? ` · ${availableLanguageCount}/${languageList.length} languages available` : "")
    : `API offline - cannot reach ${config.apiBase}`;
  apiStatusElement.querySelector(".label").textContent = isApiOnline ? "API online" : "API offline";
}
updateApiStatus();
setInterval(updateApiStatus, config.healthPollMs);

if (!window.CodeMirror) {
  console.warn("CodeMirror did not load. Using the plain-text editor fallback.");
}
