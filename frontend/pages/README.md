# Pages in MPLab

| Page | Menu item | Frontend | Data from | Folder |
|---|---|---|---|---|
| Exercise list, solving an exercise, my results | Exercises | Group 3 (done) | Groups 4, 5, 6 | `pages/exercises/` |
| Create exercises, test cases, view submissions, feedback | Lecturer | Group 3 (done) | Groups 4, 5, 6 | `pages/lecturer/` |
| Run the same problem in several languages | Compare | Group 3 (done) | `/api/execute` only | `pages/compare/` |

**Groups 4, 5 and 6:** you don't need to build these pages. Please provide the endpoints in `docs/week6/exercise-pages-frontend.md` (exercises, submissions, re-running tests, feedback). Until they exist, the pages run on demo data stored in the browser. If you use different URLs, tell us, or change `ENDPOINTS` at the top of `pages/shared/data.js` in a pull request.

**Group 9:** the Compare page is there; you can add problems in `pages/compare/programs.js`.

The rest of this file is for adding a **new** page.

## Steps

1. Copy `pages/_template/` to a new folder, e.g. `pages/statistics/`.
2. In `index.js`, change the heading, the endpoint (`api.get("/questions")`) and the table columns.
3. Add your page to `js/pages.js` with `enabled: true`. The menu label is set there too.
4. Run the site locally (see `frontend/README.md`) and open your page from the menu.
5. Open a pull request and ask someone from Group 3 to review it.

If your page throws an error, the rest of the site still works. Your page will show a "crashed" message and the details end up in the browser console.

## What your module must export

```js
export default {
  render(container, params) {
    // build the page inside `container`
    // params = query string, e.g. #/exercises?id=3 -> params.get("id")
    return () => { /* optional: clean up when the user leaves */ };
  },
};
```

## Things you can import

| From | What | Use it for |
|---|---|---|
| `js/api.js` | `api.get / post / put / del(path, data)` | Calling your group's endpoints. Always resolves with `{ ok, http, data, error }`, never throws |
| `js/api.js` | `execute({ language, source_code, stdin })` | Running code (same as the playground) |
| `js/code-panel.js` | `createCodePanel(host, options)` | Editor + Run + optional Submit button for exercise pages |
| `js/ui.js` | `pageHeader`, `card`, `table`, `rowButton`, `keepFocus`, `button`, `badge`, `statusBadge`, `field`, `input`, `select`, `textarea`, `toast`, `confirmDialog`, `loading`, `emptyState`, `errorBox`, `formatMs` | Building the page so it matches the rest of MPLab |
| `js/error-display.js` | `errorSummary(result, languageId)` | Showing a failed run the same way as the other pages |
| `js/router.js` | `navigate(id, params)` | Going to another page, e.g. `navigate("exercises", { id: 3 })` |
| `js/dom.js` | `h(tag, attrs, ...children)`, `store` | Creating elements; saving small settings in the browser |
| `js/languages.js` | `LANGUAGES`, `languageById(id)` | The ten languages, with names and editor modes |

To see all the components in action, open `#/ui-kit` in the browser (it's not in the menu).

## Rules

- Use the colour variables in `css/styles.css` (`var(--accent)`, `var(--surface)` ...) instead of fixed colours, so dark mode keeps working.
- Put page-specific CSS in your own folder (`pages/exercises/exercises.css`) and load it from your page, instead of editing `styles.css`.
- Use `textContent` (or `h()`), not `innerHTML`, for anything that comes from users or the server.
- Don't change `js/api.js`, `js/router.js` or `css/styles.css` without a review from Group 3.
