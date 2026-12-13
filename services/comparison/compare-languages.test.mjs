import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import {
  CONCEPTS, DEFAULT_SELECTION, MAX_LANGUAGES, RATINGS,
  compareLanguages, getLanguageProfile, listComparableLanguages, normalizeSelection,
} from "./compare-languages.mjs";
import { LANGUAGE_DATA } from "./languages-data.mjs";

// API_SPEC.md Section 4, in order.
const SPEC_VALUES = ["c", "cpp", "java", "python", "javascript", "go", "ruby", "php", "haskell", "prolog"];

test("data covers the ten API_SPEC languages in order", () => {
  assert.deepEqual(listComparableLanguages().map((l) => l.value), SPEC_VALUES);
});

test("every language has complete, valid data", () => {
  for (const l of LANGUAGE_DATA) {
    assert.ok(l.name && l.toolchain && l.designer, `${l.value}: name/toolchain/designer`);
    assert.ok(Number.isInteger(l.firstAppeared), `${l.value}: firstAppeared`);
    assert.ok(l.paradigms.length > 0 && l.useCases.length > 0, `${l.value}: lists`);
    assert.ok(l.strengths.length > 0 && l.weaknesses.length > 0, `${l.value}: pros/cons`);
    assert.ok(l.snippets.hello.trim() && l.snippets.factorial.trim(), `${l.value}: snippets`);
    for (const [key] of CONCEPTS) assert.ok(l.concepts[key]?.value, `${l.value}: concept ${key}`);
    for (const [key] of RATINGS) {
      const r = l.ratings[key];
      assert.ok(Number.isInteger(r) && r >= 1 && r <= 5, `${l.value}: rating ${key}`);
    }
  }
});

test("normalizeSelection trims, lower-cases and removes duplicates", () => {
  assert.deepEqual(normalizeSelection(" Haskell, PYTHON ,haskell"), ["haskell", "python"]);
  assert.deepEqual(normalizeSelection(["Go", " go ", "C"]), ["go", "c"]);
  assert.deepEqual(normalizeSelection(undefined), []);
});

test("rejects too few, too many and unknown languages without throwing", () => {
  assert.equal(compareLanguages("haskell").code, "too_few");
  assert.equal(compareLanguages("haskell,haskell").code, "too_few");
  assert.equal(compareLanguages(SPEC_VALUES.slice(0, MAX_LANGUAGES + 1)).code, "too_many");
  const unknown = compareLanguages("haskell,cobol");
  assert.equal(unknown.code, "unknown_language");
  assert.deepEqual(unknown.unknown, ["cobol"]);
  assert.equal(unknown.ok, false);
});

test("the default selection is Haskell vs Python and succeeds", () => {
  const r = compareLanguages();
  assert.equal(r.ok, true);
  assert.deepEqual(r.languages.map((l) => l.value), DEFAULT_SELECTION);
});

test("Haskell vs Python: lazy vs strict, static vs dynamic, shared functional paradigm", () => {
  const r = compareLanguages(["haskell", "python"]);
  const evaluation = r.concepts.find((c) => c.key === "evaluation");
  assert.equal(evaluation.same, false);
  assert.match(evaluation.values.haskell.value, /lazy/);
  assert.equal(evaluation.values.python.value, "strict");
  assert.match(r.concepts.find((c) => c.key === "typing").values.haskell.value, /static/);
  assert.deepEqual(r.paradigms.shared, ["functional"]);
  assert.deepEqual(r.paradigms.unique.haskell, ["declarative"]);
});

test("same concept values are flagged as the same", () => {
  const r = compareLanguages(["c", "cpp", "go"]);
  assert.equal(r.concepts.find((c) => c.key === "execution").same, true);
});

test("rating leaders: highest wins, except learning curve where lowest wins; ties give no leader", () => {
  const r = compareLanguages(["haskell", "python"]);
  assert.deepEqual(r.ratings.find((x) => x.key === "learningCurve").leaders, ["python"]);
  assert.deepEqual(r.ratings.find((x) => x.key === "safety").leaders, ["haskell"]);
  const tie = compareLanguages(["c", "cpp"]).ratings.find((x) => x.key === "performance");
  assert.deepEqual(tie.leaders, []);
});

test("result contains snippets, pros/cons and a summary for every selected language", () => {
  const r = compareLanguages("haskell,java,prolog,go");
  assert.equal(r.snippets.length, 4);
  assert.equal(r.prosCons.length, 4);
  assert.ok(r.summary.length > 0 && r.summary.every((s) => typeof s === "string"));
});

test("returned objects are copies: mutating a result does not change the data", () => {
  const r = compareLanguages("haskell,python");
  r.concepts[0].values.haskell.value = "changed";
  assert.notEqual(compareLanguages("haskell,python").concepts[0].values.haskell.value, "changed");
  const p = getLanguageProfile("HASKELL");
  p.name = "changed";
  assert.equal(getLanguageProfile("haskell").name, "Haskell");
  assert.equal(getLanguageProfile("cobol"), null);
});

test("modules stay browser-safe (no Node imports)", () => {
  for (const file of ["compare-languages.mjs", "languages-data.mjs"]) {
    const source = readFileSync(new URL(file, import.meta.url), "utf8");
    assert.doesNotMatch(source, /from\s+["']node:|require\(/, file);
  }
});
