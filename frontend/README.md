# MPLab web interface (Group 3)

This is the front end for all of MPLab. It's plain HTML, CSS and JS modules with no build step, so any static web server can serve the folder.

## Running it locally

**Quickest: through the Java module** (only Java runs):

```powershell
cd languages\java
.\scripts\run-server.ps1            # http://127.0.0.1:8080
```

**Closer to the real setup: through the mock controller** (browser -> controller -> Java module). The mock takes the place of Group 2's controller for now. Java code really runs, the other languages just get a fake answer marked as mock.

```powershell
cd languages\java
.\scripts\run-server.ps1 -Port 8083
```

Then, in a second terminal from the repository root:

```powershell
python frontend\tools\mock_controller.py      # http://127.0.0.1:8000
```

To use a different backend, add `?api=` to the address, for example `http://127.0.0.1:8000/?api=http://10.0.0.5/api`.

## Pages

| Address | What it is |
|---|---|
| `#/playground` | Write, run and debug code in the ten languages |
| `#/exercises` | Students: pick an exercise, solve it, submit, see test results and feedback |
| `#/lecturer` | Lecturers: create exercises and test cases, review submissions, give grades |
| `#/compare` | Run the same problem in up to four languages side by side |
| `#/api-check` | Not in the menu. Sends test programs to every language and checks the answers against our API proposal |
| `#/ui-kit` | Not in the menu. Every shared component, for the groups building pages |

## Files

| File | What it does |
|---|---|
| `index.html` | Page shell: top bar, menu, footer |
| `env.js` | Settings for the server it's deployed on (API address, version shown in the footer) |
| `css/styles.css` | Colours (light and dark) and all shared styles |
| `js/app.js` | Starts everything: pages, theme button, API status dot |
| `js/router.js` | Switches pages using `#/...` links; `registerView()`, `navigate()` |
| `js/api.js` | All backend calls go through here. Also copes with small differences in how other groups format their responses |
| `js/pages.js` | List of the other groups' pages and the code that loads them |
| `js/ui.js` | Shared components: buttons, badges, tables, form fields, messages, dialogs |
| `js/code-panel.js` | Small editor + Run/Submit box for exercise and submission pages |
| `js/status.js` | Label and colour for each result status |
| `js/samples.js` | Test programs for the API check page |
| `js/editor.js` | The code editor (CodeMirror, or a plain textarea if it can't load) |
| `js/languages.js` | The ten languages: editor mode, starter code, paradigm group |
| `js/diagnostics.js` | Finds line numbers in compiler and runtime errors; Group 8's `describeExecution()` |
| `js/error-display.js` | The error box and line links used by every page that runs code (with Group 8) |
| `js/dom.js` | `h()` helper for creating elements, and safe browser storage |
| `js/views/` | The playground, API check and UI kit pages |
| `pages/` | The Exercises, Lecturer and Compare pages, plus `_template/` for any new page |
| `pages/shared/data.js` | Where those pages get their data: Groups 4-6's backend, or demo data until it exists |
| `vendor/codemirror-5.65.16/` | Local copy of the CodeMirror editor (MIT licence), so no internet is needed |
| `deploy/nginx-mplab.conf` | Example nginx setup for the faculty VM |
| `tests/diagnostics.test.mjs` | Error lines against real compiler output: `node frontend/tests/diagnostics.test.mjs` |
| `tests/frontend.test.mjs` | Tests that need no browser: `node --test frontend/tests/frontend.test.mjs` |
| `tools/mock_controller.py` | Stand-in for Group 2's controller, for local testing only |

## Adding a page (Groups 4, 5, 6, 9)

The Exercises, Lecturer and Compare pages are already built (frontend only). Groups 4-6 only need to provide the endpoints listed in `docs/week6/exercise-pages-frontend.md`; until then the pages run on demo data. For a brand-new page, see [pages/README.md](pages/README.md).

## Keyboard use

- **Editor:** Tab indents. Press Esc, then Tab, to move on to the next control.
- **Output / Errors / Details:** arrow keys, Home and End switch between the tabs.
- **Tables:** the first cell of each row is a button that opens the row.

## Rules for shared files

- Changes to `api.js`, `router.js`, `pages.js` or `styles.css` need a review from Group 3.
- New backend calls should go through `api.get/post/put/del` or a function in `api.js` that never throws.
- Group 8 (error reporting) may add patterns to `diagnostics.js`.
- Use the colour variables (`var(--accent)`, `var(--surface)` ...) instead of fixed colours, so dark mode keeps working.
