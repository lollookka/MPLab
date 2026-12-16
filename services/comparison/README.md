# MPLab Language Comparison

**Owner:** Group 9 (partner reviewer: Group 8)

Data and logic for the Compare page: it compares 2 to 4 of the ten MPLab languages side by side. It is written as plain ES modules with no build step and no Node-only imports, like `services/diagnostics/`, so the web client can import it directly and it keeps working when the execution API is offline.

| File | Purpose |
|---|---|
| `languages-data.mjs` | Comparison data for the ten languages, using the `value` names from API_SPEC.md Section 4 |
| `compare-languages.mjs` | `compareLanguages()` and helper functions |
| `compare-languages.test.mjs` | Unit tests |

Run the tests from the repository root:

```bash
node --test services/comparison/compare-languages.test.mjs
```

## Functions

```js
import {
  listComparableLanguages, getLanguageProfile, compareLanguages, DEFAULT_SELECTION,
} from "./compare-languages.mjs";
```

| Function | Returns |
|---|---|
| `listComparableLanguages()` | `[{ value, name, toolchain, firstAppeared, paradigms }]` in API_SPEC order. `value` and `name` match `GET /api/languages`, so the UI can merge in `available` |
| `getLanguageProfile(value)` | All data for one language, or `null` |
| `compareLanguages(selection)` | The comparison object below. `selection` is `["haskell", "python"]` or `"haskell,python"`. Defaults to Haskell vs Python. **Never throws** |

### Result of `compareLanguages()`

On success (`ok: true`):

| Field | Meaning |
|---|---|
| `languages` | `[{ value, name, toolchain }]`, the column order |
| `overview` | Year, designer, paradigms and use cases per language |
| `concepts` | Table rows: `{ key, label, values: { <value>: { value, note } }, same }`. Show `value` in the cell and `note` as a tooltip. Highlight rows where `same` is `false` |
| `paradigms` | `{ shared: [...], unique: { <value>: [...] } }` |
| `ratings` | `{ key, label, values: { <value>: 1-5 }, leaders: [...] }` for bars. Learning curve: 5 is hardest |
| `prosCons` | Strengths and weaknesses per language |
| `snippets` | `{ value, name, hello, factorial }` code samples (put in `.console` or the editor) |
| `summary` | Ready-to-show sentences |

Concept rows: execution model, type system, evaluation strategy, memory management, scope, parameter passing, error handling, object orientation, concurrency.

On failure the object is `{ ok: false, code, error }`, where `code` is `too_few`, `too_many` or `unknown_language` (the last also has `unknown: [...]`). Show `error` to the user.

## Using it from the front end (Member 6)

The `compare` page is currently an empty placeholder in `frontend/js/views/placeholders.js`. Register a view with the same id, as described in `frontend/README.md`:

```js
import { h } from "../dom.js";
import { compareLanguages, listComparableLanguages } from "<path to services/comparison>/compare-languages.mjs";

export const compareView = {
  id: "compare",
  title: "Compare",
  render(container) {
    const result = compareLanguages(["haskell", "python"]);
    if (!result.ok) { container.append(h("p.muted", result.error)); return; }
    // build the table from result.concepts, bars from result.ratings, etc.
  },
};
```

**Open point for deployment:** the web interface is served from the `frontend/` folder, but this module lives in `services/comparison/`, outside it. Agree with Group 3 (frontend) and Group 10 (deployment) how it gets served, for example the reverse proxy also exposing `/services/comparison/`, or copying the two `.mjs` files next to the views. No backend change is needed, because there is no server: the comparison runs in the browser.

## Notes on the data

- Concept `value` labels are compared as exact text, so two languages are "the same" on a row only when the labels match. Keep wording consistent when editing.
- `ratings` are 1 to 5 classroom estimates, not benchmarks. Justify them in the report.
- Code snippets for C, C++, Python and JavaScript were compiled and run; the others should be checked in MPLab itself.
- To add or change a language, edit `languages-data.mjs`. No other code changes are needed.
