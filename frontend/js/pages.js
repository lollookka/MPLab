// Pages hosted inside MPLab under frontend/pages/.
// Group 9 registers Compare directly via frontend/js/views/compare.js.

export const EXTERNAL_PAGES = [
  { id: "exercises", title: "Exercises", owner: "Groups 4 & 6", module: "../pages/exercises/index.js", enabled: true },
  { id: "lecturer", title: "Lecturer", owner: "Groups 4, 5 & 6", module: "../pages/lecturer/index.js", enabled: true },
];

/**
 * Registers all pages up front, then imports the enabled ones.
 * If a module fails to load the page stays blank and the error is logged.
 */
export async function loadExternalPages(registerView) {
  for (const page of EXTERNAL_PAGES) {
    registerView({ id: page.id, title: page.title, owner: page.owner, render: () => {} });
  }

  for (const page of EXTERNAL_PAGES.filter((p) => p.enabled)) {
    try {
      const mod = await import(page.module);
      const view = mod.default;
      if (!view || typeof view.render !== "function") {
        console.warn(`[MPLab] ${page.module} has no default export with a render() function`);
        continue;
      }
      registerView({ ...view, id: page.id, title: page.title, owner: page.owner });
    } catch (err) {
      console.warn(`[MPLab] Could not load the ${page.title} page (${page.owner}):`, err);
    }
  }
}
