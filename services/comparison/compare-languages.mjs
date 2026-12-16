// MPLab language comparison logic (Group 9).
// Pure functions with no Node or DOM dependencies: the web client can import them directly, and the
// unit tests run them under Node. Nothing here touches the network, so it works even when the
// execution API is offline.
import { LANGUAGE_DATA } from "./languages-data.mjs";

export const MIN_LANGUAGES = 2;
export const MAX_LANGUAGES = 4;
export const DEFAULT_SELECTION = ["haskell", "python"];

/** Concept rows shown in the comparison table, in display order. Keys match `concepts` in the data. */
export const CONCEPTS = [
  ["execution", "Execution model"],
  ["typing", "Type system"],
  ["evaluation", "Evaluation strategy"],
  ["memory", "Memory management"],
  ["scope", "Scope"],
  ["parameterPassing", "Parameter passing"],
  ["errorHandling", "Error handling"],
  ["objectOrientation", "Object orientation"],
  ["concurrency", "Concurrency"],
];

/** Rating rows. For learningCurve a LOWER number is better (easier). */
export const RATINGS = [
  ["performance", "Runtime performance"],
  ["readability", "Readability"],
  ["learningCurve", "Learning curve (5 = hardest)"],
  ["ecosystem", "Ecosystem size"],
  ["safety", "Safety / error prevention"],
];

const byValue = new Map(LANGUAGE_DATA.map((l) => [l.value, l]));

/** The ten languages in API_SPEC order, using the same `value` / `name` fields as GET /api/languages. */
export function listComparableLanguages() {
  return LANGUAGE_DATA.map(({ value, name, toolchain, firstAppeared, paradigms }) => ({
    value, name, toolchain, firstAppeared, paradigms: [...paradigms],
  }));
}

/** Full data for one language, or null if `value` is not one of the ten. */
export function getLanguageProfile(value) {
  const found = byValue.get(String(value ?? "").trim().toLowerCase());
  return found ? structuredClone(found) : null;
}

const fail = (code, error, extra = {}) => ({ ok: false, code, error, ...extra });

/** Accepts ["Haskell","python"] or "haskell,python"; trims, lower-cases and removes duplicates. */
export function normalizeSelection(input) {
  const raw = Array.isArray(input) ? input : String(input ?? "").split(",");
  return [...new Set(raw.map((s) => String(s).trim().toLowerCase()).filter(Boolean))];
}

function compareConcepts(selected) {
  return CONCEPTS.map(([key, label]) => {
    const values = Object.fromEntries(selected.map((l) => [l.value, { ...l.concepts[key] }]));
    const distinct = new Set(Object.values(values).map((v) => v.value));
    return { key, label, values, same: distinct.size === 1 };
  });
}

function compareParadigms(selected) {
  const shared = selected[0].paradigms.filter((p) => selected.every((l) => l.paradigms.includes(p)));
  const unique = Object.fromEntries(
    selected.map((l) => [l.value, l.paradigms.filter((p) => !shared.includes(p))]),
  );
  return { shared, unique };
}

function compareRatings(selected) {
  return RATINGS.map(([key, label]) => {
    const values = Object.fromEntries(selected.map((l) => [l.value, l.ratings[key]]));
    const nums = Object.values(values);
    const best = key === "learningCurve" ? Math.min(...nums) : Math.max(...nums);
    const allTied = Math.min(...nums) === Math.max(...nums);
    const leaders = allTied ? [] : Object.keys(values).filter((v) => values[v] === best);
    return { key, label, values, leaders };
  });
}

const joinNames = (names) =>
  names.length <= 1 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names[names.length - 1]}`;

/** Short plain-English findings the UI can show without any extra logic. */
function buildSummary(selected, concepts, paradigms, ratings) {
  const out = [];
  const row = (key) => concepts.find((c) => c.key === key);
  const names = (list) => joinNames(list.map((l) => l.name));
  const groupBy = (key) => {
    const groups = new Map();
    for (const l of selected) {
      const v = l.concepts[key].value;
      groups.set(v, [...(groups.get(v) ?? []), l]);
    }
    return groups;
  };
  const describeGroups = (key) =>
    [...groupBy(key)].map(([v, ls]) => `${names(ls)} ${ls.length === 1 ? "is" : "are"} ${v}`).join("; ");

  for (const [key, label] of [["typing", "Typing"], ["execution", "Execution"], ["evaluation", "Evaluation"]]) {
    const r = row(key);
    if (r.same) out.push(`${label} is the same for all: ${Object.values(r.values)[0].value}.`);
    else out.push(`${label} differs: ${describeGroups(key)}.`);
  }
  if (paradigms.shared.length) out.push(`Shared paradigm: ${joinNames(paradigms.shared)}.`);
  else out.push("These languages share no paradigm.");

  const differing = concepts.filter((c) => !c.same).length;
  out.push(`${differing} of ${concepts.length} language concepts differ between the selected languages.`);

  for (const r of ratings) {
    if (r.leaders.length !== 1) continue;
    const winner = selected.find((l) => l.value === r.leaders[0]).name;
    out.push(r.key === "learningCurve" ? `${winner} is the easiest to learn.` : `${winner} leads in ${r.label.toLowerCase()}.`);
  }
  return out;
}

/**
 * Compare 2-4 languages. Never throws.
 * @param {string[]|string} selection  language values, e.g. ["haskell", "python"] or "haskell,python"
 * @returns {{ok: true, ...}|{ok: false, code: string, error: string}}
 */
export function compareLanguages(selection = DEFAULT_SELECTION) {
  const values = normalizeSelection(selection);
  if (values.length < MIN_LANGUAGES) {
    return fail("too_few", `Select at least ${MIN_LANGUAGES} different languages.`);
  }
  if (values.length > MAX_LANGUAGES) {
    return fail("too_many", `Select at most ${MAX_LANGUAGES} languages.`);
  }
  const unknown = values.filter((v) => !byValue.has(v));
  if (unknown.length) {
    return fail("unknown_language", `Unknown language: ${unknown.join(", ")}`, { unknown });
  }

  const selected = values.map((v) => byValue.get(v));
  const concepts = compareConcepts(selected);
  const paradigms = compareParadigms(selected);
  const ratings = compareRatings(selected);

  return structuredClone({
    ok: true,
    languages: selected.map(({ value, name, toolchain }) => ({ value, name, toolchain })),
    overview: selected.map(({ value, name, firstAppeared, designer, paradigms: p, useCases }) => ({
      value, name, firstAppeared, designer, paradigms: p, useCases,
    })),
    concepts,
    paradigms,
    ratings,
    prosCons: selected.map(({ value, name, strengths, weaknesses }) => ({ value, name, strengths, weaknesses })),
    snippets: selected.map(({ value, name, snippets }) => ({ value, name, ...snippets })),
    summary: buildSummary(selected, concepts, paradigms, ratings),
  });
}
