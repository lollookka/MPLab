// Student Exercises page (aligned with Group 4 /api/questions & Group 6 /api/submissions):
//   #/exercises                      -> Exercises split-pane (list + detail + editor + latest submission)
//   #/exercises?id=1                 -> Exercises split-pane with question 1 selected
//   #/exercises?tab=submissions      -> My submissions split-pane (history table + submission detail)
import { h, store } from "../../js/dom.js";
import { navigate } from "../../js/router.js";
import { LANGUAGES, languageById } from "../../js/languages.js";
import { createCodePanel } from "../../js/code-panel.js";
import { button, card, emptyState, errorBox, input, loading, select, toast } from "../../js/ui.js";
import {
  dataMode, getQuestion, getSubmission, listQuestions, listSubmissions, resetDemoData, submitSolution,
} from "../shared/data.js";
import { demoBanner, formatDate, languageBadge, submissionStatusBadge, testPills } from "../shared/results.js";

export default {
  render(container, params) {
    const state = { gone: false, panel: null };
    const activeTab = params.get("tab") === "submissions" ? "submissions" : "exercises";

    const top = h("div");
    const subNav = renderSubNav(activeTab, () => {
      if (!state.gone) navigate("exercises", activeTab === "submissions" ? { tab: "submissions" } : { id: params.get("id") || "" });
    });
    const body = h("div");
    container.append(top, subNav, body);

    dataMode().then((mode) => {
      if (mode === "demo" && !state.gone) {
        top.append(demoBanner(() => { resetDemoData(); toast("Demo data reset"); navigate("exercises", { r: Date.now() }); }));
      }
    });

    if (activeTab === "submissions") renderSubmissionsTab(body, state);
    else renderExercisesTab(body, params, state);

    return () => {
      state.gone = true;
      if (state.panel) state.panel.destroy();
    };
  },
};

const studentId = () => (store.get("studentName", "") || "").trim();
const questionIdOf = (s) => s.question_id ?? s.exercise_id;
const attemptOf = (s) => s.attempt_number ?? s.attempt ?? 1;

function formatMark(sub) {
  if (sub.mark == null || sub.mark === "") return "–";
  const max = sub.max_mark ?? 100;
  return `${sub.mark} / ${max}`;
}

function renderSubNav(active, onNameChange) {
  const tab = (id, label, href) =>
    h("a.tab" + (active === id ? ".active" : ""), { href }, label);

  const nameInput = input({
    value: studentId(),
    placeholder: "Your name / matric no.",
    autocomplete: "name",
    "aria-label": "Submitting as (student_id)",
  });
  nameInput.classList.add("inline-name-input");
  nameInput.addEventListener("change", () => {
    store.set("studentName", nameInput.value.trim());
    onNameChange();
  });

  return h("div.subnav-bar",
    h("div.tabs.page-tabs",
      tab("exercises", "Exercises", "#/exercises"),
      tab("submissions", "My submissions", "#/exercises?tab=submissions")),
    h("div.inline-name", h("span.muted", "Submitting as"), nameInput));
}

// ---- Page 1: Exercises split-pane --------------------------------------------------------------

function renderExercisesTab(body, params, state) {
  const search = input({ type: "search", placeholder: "Search exercises" });
  const listHost = h("div.side-list", loading("Loading exercises..."));
  const detailHost = h("div.split-main", loading("Select an exercise..."));

  body.append(
    h("div.split-pane",
      h("aside.split-side.card",
        h("div.card-body",
          h("label.field-label", "Search"),
          search,
          listHost)),
      detailHost));

  let exercises = [];
  let latestByEx = new Map();
  let selectedId = params.get("id") ? Number(params.get("id")) : null;
  let preloadCode = params.get("codeFrom") ? Number(params.get("codeFrom")) : null;

  function drawList() {
    const q = search.value.trim().toLowerCase();
    const shown = exercises.filter((e) =>
      !q || e.title.toLowerCase().includes(q) || (e.description || "").toLowerCase().includes(q));

    if (!shown.length) {
      listHost.replaceChildren(emptyState(exercises.length ? "No matching exercises." : "No published exercises yet."));
      return;
    }
    listHost.replaceChildren(...shown.map((e) => {
      const sub = latestByEx.get(e.id);
      const isSelected = e.id === selectedId;
      return h("button.side-item" + (isSelected ? ".active" : ""), {
        type: "button",
        onclick: () => selectExercise(e.id),
      },
        h("strong.side-item-title", e.title),
        h("div.row", languageBadge(e.language), submissionStatusBadge(sub)));
    }));
  }

  async function selectExercise(id, prefillSub = null) {
    selectedId = id;
    drawList();
    if (state.panel) {
      state.panel.destroy();
      state.panel = null;
    }
    detailHost.replaceChildren(loading("Loading exercise..."));

    const res = await getQuestion(id, { include_hidden: false });
    if (state.gone) return;
    if (!res.ok) {
      detailHost.replaceChildren(errorBox("Could not load exercise: " + res.error, () => selectExercise(id)));
      return;
    }
    const ex = res.data;
    const visibleTests = (ex.test_cases || []).filter((t) => !t.is_hidden);
    const hiddenCount = Number(ex.hidden_test_count ?? 0);
    const totalTests = visibleTests.length + hiddenCount;
    const sample = visibleTests[0] || null;
    const draftKey = `draft.exercise.${ex.id}`;
    const initialLang = (prefillSub && prefillSub.language) || ex.language || "java";
    const initialCode = (prefillSub && prefillSub.source_code)
      || store.get(draftKey)
      || languageById(initialLang).template;

    const sampleBlock = visibleTests.length
      ? h("div.stack",
          ...visibleTests.map((t, idx) => h("div.sample-grid",
            h("div.sample-box",
              h("div.muted", visibleTests.length > 1 ? `Sample input ${idx + 1}` : "Sample input"),
              h("pre.cell-pre", t.stdin || "(empty)")),
            h("div.sample-box",
              h("div.muted", visibleTests.length > 1 ? `Sample output ${idx + 1}` : "Sample output"),
              h("pre.cell-pre", t.expected_stdout || "(empty)")))))
      : null;

    const testSummary = hiddenCount > 0
      ? `${visibleTests.length} sample · ${hiddenCount} hidden test${hiddenCount === 1 ? "" : "s"}`
      : `${totalTests} test case${totalTests === 1 ? "" : "s"}`;

    const detailCard = card(
      h("div.detail-head",
        h("div",
          h("h2.detail-title", ex.title),
          h("p.task-text", ex.description || "")),
        h("div.row.detail-pills",
          h("span.pill.lang-pill", `Required: ${languageById(initialLang).name}`),
          ex.max_mark != null ? h("span.pill", `Max mark: ${ex.max_mark}`) : null,
          h("span.pill", testSummary))),
      sampleBlock);

    const editorWrap = h("div");
    const progressLine = h("div.muted.small-note");
    const latestHost = h("div");

    let chosenLang = initialLang;
    const langPicker = !ex.language
      ? h("div.row.lang-choose",
          h("span.muted", "Language:"),
          select(LANGUAGES.map((l) => ({ value: l.id, label: l.name })), chosenLang, (v) => {
            chosenLang = v;
            if (state.panel) state.panel.setLanguage(v);
          }))
      : null;

    const helperNote = h("p.muted.small-note",
      `Run only tries the code. Submit saves your solution and runs all ${totalTests} test case${totalTests === 1 ? "" : "s"}.`);

    detailHost.replaceChildren(detailCard, h("div.stack", langPicker, editorWrap, helperNote, progressLine, latestHost));

    state.panel = createCodePanel(editorWrap, {
      language: chosenLang,
      code: initialCode,
      height: 270,
      submitLabel: "Submit solution",
      onSubmit: async (code, langId) => {
        const sid = studentId() || "Student";
        if (!studentId()) store.set("studentName", sid);
        store.set(draftKey, code);
        progressLine.textContent = `Running test cases (0/${totalTests})...`;
        const subRes = await submitSolution(
          { exercise: ex, student_id: sid, language: langId, source_code: code },
          (done, total) => { progressLine.textContent = `Running test cases (${done}/${total})...`; });
        progressLine.textContent = "";
        if (state.gone) return;
        if (!subRes.ok) {
          toast("Submission failed: " + subRes.error, "bad");
          return;
        }
        latestByEx.set(ex.id, subRes.data);
        drawList();
        renderLatestSubmission(latestHost, subRes.data);
        toast("Solution submitted");
      },
    });
    if (sample && sample.stdin) state.panel.setStdin(sample.stdin);

    const currentSub = latestByEx.get(ex.id);
    if (currentSub) {
      if (Array.isArray(currentSub.results)) {
        renderLatestSubmission(latestHost, currentSub);
      } else {
        const full = await getSubmission(currentSub.id, { role: "student" });
        if (!state.gone && full.ok) {
          latestByEx.set(ex.id, full.data);
          renderLatestSubmission(latestHost, full.data);
        }
      }
    }
  }

  function renderLatestSubmission(host, sub) {
    const attemptLabel = `Attempt ${attemptOf(sub)} · ${formatDate(sub.submitted_at)}`;
    const reviewed = sub.review_status === "reviewed" || !!sub.feedback;
    host.replaceChildren(
      card(
        h("div.latest-head",
          h("strong", "Latest submission"),
          submissionStatusBadge(sub),
          h("span.muted", attemptLabel)),
        Array.isArray(sub.results) ? testPills(sub.results) : null,
        h("div.latest-feedback.muted",
          "Lecturer feedback: ",
          reviewed && sub.feedback ? h("span", sub.feedback) : "Not reviewed yet")));
  }

  async function load() {
    const sid = studentId();
    const [exRes, subRes] = await Promise.all([
      listQuestions({ include_archived: false }),
      listSubmissions(sid ? { student_id: sid, latest_only: true } : { latest_only: true }),
    ]);
    if (state.gone) return;
    if (!exRes.ok) {
      listHost.replaceChildren(errorBox("Could not load exercises: " + exRes.error, load));
      return;
    }
    exercises = (exRes.data || []).filter((e) => !e.is_archived);
    latestByEx = new Map();
    for (const s of (subRes.data || [])) {
      const qid = questionIdOf(s);
      if (!latestByEx.has(qid)) latestByEx.set(qid, s);
    }
    if (!exercises.length) {
      drawList();
      detailHost.replaceChildren(emptyState("No exercises published yet.", "Ask your lecturer to publish an exercise."));
      return;
    }
    const target = exercises.some((e) => e.id === selectedId) ? selectedId : exercises[0].id;
    let prefillSub = null;
    if (preloadCode) {
      const full = await getSubmission(preloadCode, { role: "student" });
      if (full.ok) prefillSub = full.data;
      preloadCode = null;
    }
    selectExercise(target, prefillSub);
  }

  search.addEventListener("input", drawList);
  load();
}

// ---- Page 2: My submissions split-pane ---------------------------------------------------------

function renderSubmissionsTab(body, state) {
  const exFilter = select([{ value: "", label: "All exercises" }], "");
  const statusFilter = select([
    { value: "", label: "Any status" },
    { value: "passed", label: "Passed" },
    { value: "partial", label: "Partial" },
    { value: "compile_error", label: "Compile error" },
    { value: "runtime_error", label: "Runtime error" },
    { value: "timeout", label: "Timeout" },
  ], "");
  const tableHost = h("div", loading("Loading submissions..."));
  const detailHost = h("aside.split-detail", emptyState("Select a submission to see details."));

  body.append(
    h("div.split-pane.split-wide-left",
      h("section.card.split-main",
        h("div.card-body",
          h("div.filters",
            h("div.filter-field", h("label.field-label", "Exercise"), exFilter),
            h("div.filter-field", h("label.field-label", "Status"), statusFilter)),
          tableHost)),
      detailHost));

  let allSubs = [];
  let exTitles = new Map();
  let selectedId = null;

  function drawTable() {
    if (!allSubs.length) {
      tableHost.replaceChildren(emptyState("No submissions yet.", "Submit a solution from the Exercises tab to see it here."));
      detailHost.replaceChildren(emptyState("No submission selected."));
      return;
    }
    if (!allSubs.some((s) => s.id === selectedId)) selectedId = allSubs[0].id;

    const tbl = h("table.tbl.clickable-rows",
      h("thead", h("tr",
        h("th", "Exercise"), h("th", "Language"), h("th", "Submitted"),
        h("th", "Tests"), h("th", "Mark"), h("th", "Feedback"))),
      h("tbody", ...allSubs.map((s) => {
        const active = s.id === selectedId;
        const qid = questionIdOf(s);
        const title = s.exercise_title || exTitles.get(qid) || `Question #${qid}`;
        const label = `${title} · attempt ${attemptOf(s)}`;
        const reviewed = s.review_status === "reviewed" || !!s.feedback || s.mark != null;
        return h("tr" + (active ? ".active-row" : ""), {
          onclick: () => { selectedId = s.id; drawTable(); },
        },
          h("td", active ? h("strong", label) : label),
          h("td", languageById(s.language).name),
          h("td.muted", formatDate(s.submitted_at)),
          h("td", submissionStatusBadge(s, { short: true })),
          h("td", formatMark(s)),
          h("td.muted", reviewed ? "Reviewed" : "Not reviewed"));
      })));

    tableHost.replaceChildren(h("div.table-wrap", tbl));
    loadDetail(selectedId);
  }

  async function loadDetail(id) {
    detailHost.replaceChildren(loading("Loading submission..."));
    const res = await getSubmission(id, { role: "student" });
    if (state.gone || selectedId !== id) return;
    if (!res.ok) {
      detailHost.replaceChildren(errorBox("Could not load submission: " + res.error, () => loadDetail(id)));
      return;
    }
    const sub = res.data;
    const qid = questionIdOf(sub);
    const title = sub.exercise_title || exTitles.get(qid) || `Question #${qid}`;
    const results = sub.results || [];
    const shownTests = results.slice(0, 3);
    const extra = results.length - shownTests.length;

    const testList = h("div.sub-test-list",
      h("div.muted.small-note", "Test results"),
      ...shownTests.map((r, i) => {
        const idx = r.test_index ?? (i + 1);
        const hidden = r.visible_to_student === false || r.visible_to_student === 0 || !!r.hidden;
        const preview = hidden ? "Hidden test" : JSON.stringify(r.stdin ?? r.input ?? "");
        const st = r.execute_status ?? r.status;
        const verdict = r.passed ? h("span.good", "Passed")
          : h("span.weak", st && st !== "success" ? st.replace(/_/g, " ") : "Failed");
        return h("div.sub-test-row", h("span", `Test ${idx} · ${preview}`), verdict);
      }),
      extra > 0 ? h("div.muted.small-note", `+ ${extra} more`) : null);

    const markLabel = sub.mark != null ? ` · Mark ${formatMark(sub)}` : "";
    const fbBox = h("div.sub-fb-box",
      h("div.muted.small-note", `Lecturer feedback${markLabel}`),
      h("p", sub.feedback || "Not reviewed yet."));

    const viewCodeBtn = button("View submitted code", {
      variant: "ghost",
      onClick: () => navigate("exercises", { id: qid, codeFrom: sub.id }),
    });

    detailHost.replaceChildren(
      card(
        h("div.latest-head",
          h("h3.detail-sub-title", title),
          h("span.spacer"),
          submissionStatusBadge(sub)),
        testList,
        fbBox,
        h("div", viewCodeBtn)));
  }

  async function loadSubmissions() {
    tableHost.replaceChildren(loading("Loading submissions..."));
    const filter = { include_results: false };
    if (studentId()) filter.student_id = studentId();
    if (exFilter.value) filter.question_id = exFilter.value;
    if (statusFilter.value) filter.status = statusFilter.value;
    const subRes = await listSubmissions(filter);
    if (state.gone) return;
    if (!subRes.ok) {
      tableHost.replaceChildren(errorBox("Could not load submissions: " + subRes.error, loadSubmissions));
      return;
    }
    allSubs = subRes.data || [];
    drawTable();
  }

  async function init() {
    const exRes = await listQuestions({ include_archived: true });
    if (state.gone) return;
    exTitles = new Map((exRes.data || []).map((e) => [e.id, e.title]));
    exFilter.replaceChildren(
      h("option", { value: "" }, "All exercises"),
      ...(exRes.data || []).map((e) => h("option", { value: String(e.id) }, e.title)));
    await loadSubmissions();
  }

  exFilter.addEventListener("change", loadSubmissions);
  statusFilter.addEventListener("change", loadSubmissions);
  init();
}
