// Lecturer page (aligned with Group 6's finalized /api/submissions contract):
//   #/lecturer                      -> Questions & test cases split-pane
//   #/lecturer?tab=submissions      -> Submissions & grading split-pane
import { h } from "../../js/dom.js";
import { navigate } from "../../js/router.js";
import { LANGUAGES } from "../../js/languages.js";
import {
  badge, button, card, confirmDialog, emptyState, errorBox, field, input, loading, select, textarea, toast,
} from "../../js/ui.js";
import {
  dataMode, deleteExercise, getExercise, getSubmission, listExercises, listSubmissions,
  resetDemoData, retestSubmission, saveExercise, saveFeedback,
} from "../shared/data.js";
import { demoBanner, formatDate, languageBadge, resultsTable, submissionStatusBadge } from "../shared/results.js";

export default {
  render(container, params) {
    const state = { gone: false };
    const activeTab = params.get("tab") === "submissions" ? "submissions" : "questions";

    const top = h("div");
    const tabBar = h("div.subnav-bar",
      h("div.tabs.page-tabs",
        h("a.tab" + (activeTab === "questions" ? ".active" : ""), { href: "#/lecturer" }, "Questions & test cases"),
        h("a.tab" + (activeTab === "submissions" ? ".active" : ""), { href: "#/lecturer?tab=submissions" }, "Submissions & grading")));
    const body = h("div");
    container.append(top, tabBar, body);

    dataMode().then((mode) => {
      if (mode === "demo" && !state.gone) {
        top.append(demoBanner(() => { resetDemoData(); toast("Demo data reset"); navigate("lecturer", { r: Date.now() }); }));
      }
    });

    if (activeTab === "submissions") renderSubmissionsTab(body, params, state);
    else renderQuestionsTab(body, params, state);

    return () => { state.gone = true; };
  },
};

const studentIdOf = (s) => s.student_id ?? s.student ?? "Student";
const questionIdOf = (s) => s.question_id ?? s.exercise_id;
const attemptOf = (s) => s.attempt_number ?? s.attempt ?? 1;

// ---- Page 4: Questions & test cases split-pane -------------------------------------------------

function renderQuestionsTab(body, params, state) {
  const newBtn = button("+ New question", { variant: "primary", onClick: () => openEditor(null) });
  newBtn.classList.add("full-width-btn");
  const listHost = h("div.side-list", loading("Loading questions..."));
  const editorHost = h("div.split-main", loading("Select a question..."));

  body.append(
    h("div.split-pane",
      h("aside.split-side.card", h("div.card-body", newBtn, listHost)),
      editorHost));

  let exercises = [];
  let selectedId = params.get("edit") && params.get("edit") !== "new" ? Number(params.get("edit")) : null;

  function drawList() {
    if (!exercises.length) {
      listHost.replaceChildren(emptyState("No questions yet.", "Click + New question to add one."));
      return;
    }
    listHost.replaceChildren(...exercises.map((e) => {
      const count = e.test_case_count ?? (e.test_cases || []).length;
      const isPub = e.published !== false;
      return h("button.side-item" + (e.id === selectedId ? ".active" : ""), {
        type: "button",
        onclick: () => openEditor(e.id),
      },
        h("strong.side-item-title", e.title),
        h("div.row",
          languageBadge(e.language),
          h("span.muted.small-note", `${count} test${count === 1 ? "" : "s"}`),
          badge(isPub ? "Published" : "Draft", isPub ? "ok" : "muted")));
    }));
  }

  async function openEditor(id) {
    selectedId = id;
    drawList();

    let ex;
    if (id == null) {
      ex = {
        id: null,
        title: "",
        language: "java",
        difficulty: "Easy",
        published: false,
        description: "",
        starter_code: "",
        test_cases: [{ input: "", expected_output: "", hidden: false, points: 1 }],
      };
    } else {
      editorHost.replaceChildren(loading("Loading question..."));
      const res = await getExercise(id);
      if (state.gone) return;
      if (!res.ok) {
        editorHost.replaceChildren(errorBox("Could not load question: " + res.error, () => openEditor(id)));
        return;
      }
      ex = structuredClone(res.data);
      if (!ex.test_cases || !ex.test_cases.length) {
        ex.test_cases = [{ input: "", expected_output: "", hidden: false, points: 1 }];
      }
    }

    const titleIn = input({ value: ex.title || "", placeholder: "e.g. Sum of two numbers" });
    // Group 6 v1: language must be one of the 10 lowercase API_SPEC §4 values (no "any")
    const langOpts = LANGUAGES.map((l) => ({ value: l.id, label: l.name }));
    const langSel = select(langOpts, ex.language || "java");
    const descIn = textarea({ value: ex.description || "", rows: 3, placeholder: "Describe the task and input/output format..." });

    const rows = (ex.test_cases || []).map((t) => ({
      input: t.input ?? "",
      expected_output: t.expected_output ?? "",
      hidden: !!t.hidden,
      points: Number(t.points) || 1,
    }));

    const tbody = h("tbody");

    function drawTestRows() {
      tbody.replaceChildren(...rows.map((r, i) => {
        const inBox = input({ value: r.input, placeholder: "stdin" });
        inBox.classList.add("mono-input");
        inBox.addEventListener("input", () => { r.input = inBox.value; });

        const outBox = input({ value: r.expected_output, placeholder: "expected stdout" });
        outBox.classList.add("mono-input");
        outBox.addEventListener("input", () => { r.expected_output = outBox.value; });

        const visSel = select([
          { value: "yes", label: "Yes (sample)" },
          { value: "no", label: "No" },
        ], r.hidden ? "no" : "yes", (v) => { r.hidden = v === "no"; });

        const rmBtn = button("Remove", {
          variant: "ghost",
          onClick: () => {
            if (rows.length <= 1) return toast("Keep at least one test case", "warn");
            rows.splice(i, 1);
            drawTestRows();
          },
        });
        rmBtn.classList.add("link-danger");

        return h("tr",
          h("td.muted", String(i + 1)),
          h("td", inBox),
          h("td", outBox),
          h("td", visSel),
          h("td.align-right", rmBtn));
      }));
    }
    drawTestRows();

    const addTestBtn = button("+ Add test case", {
      variant: "ghost",
      onClick: () => {
        rows.push({ input: "", expected_output: "", hidden: true, points: 1 });
        drawTestRows();
      },
    });

    async function persist(published) {
      const title = titleIn.value.trim();
      if (!title) return toast("Please enter a question title", "warn");
      const payload = {
        ...ex,
        title,
        language: langSel.value,
        description: descIn.value.trim(),
        published,
        test_cases: rows.map((r, i) => ({ ...r, id: i + 1 })),
      };
      const saved = await saveExercise(payload);
      if (state.gone) return;
      if (!saved.ok) return toast("Could not save: " + saved.error, "bad");
      toast(published ? "Published to students" : "Saved as draft");
      await reload(saved.data.id);
    }

    const delBtn = ex.id
      ? button("Delete question", {
          variant: "ghost",
          onClick: async () => {
            const yes = await confirmDialog({
              title: `Delete "${ex.title}"?`,
              text: "Students won't see it any more. This can't be undone.",
              confirmLabel: "Delete",
              danger: true,
            });
            if (!yes) return;
            const d = await deleteExercise(ex.id);
            if (!d.ok) return toast("Could not delete: " + d.error, "bad");
            toast("Question deleted");
            await reload(null);
          },
        })
      : null;
    if (delBtn) delBtn.classList.add("btn-danger-outline");

    const draftBtn = button("Save as draft", { variant: "ghost", onClick: () => persist(false) });
    const pubBtn = button("Publish to students", { variant: "primary", onClick: () => persist(true) });

    editorHost.replaceChildren(
      card(
        h("div.two-cols",
          field("Title", titleIn),
          field("Required language", langSel)),
        field("Description shown to students", descIn),
        h("div.section-head",
          h("h3", "Test cases"),
          addTestBtn),
        h("div.table-wrap",
          h("table.tbl",
            h("thead", h("tr",
              h("th", "#"), h("th", "Input (stdin)"), h("th", "Expected output"),
              h("th", "Visible to students"), h("th", ""))),
            tbody)),
        h("div.form-actions.editor-footer",
          delBtn,
          h("span.spacer"),
          draftBtn,
          pubBtn)));
  }

  async function reload(selectAfter) {
    const res = await listExercises();
    if (state.gone) return;
    if (!res.ok) {
      listHost.replaceChildren(errorBox("Could not load questions: " + res.error, () => reload(selectAfter)));
      return;
    }
    exercises = res.data || [];
    if (!exercises.length) {
      selectedId = null;
      drawList();
      openEditor(null);
      return;
    }
    const target = selectAfter && exercises.some((e) => e.id === selectAfter) ? selectAfter
      : selectedId && exercises.some((e) => e.id === selectedId) ? selectedId : exercises[0].id;
    openEditor(target);
  }

  reload(selectedId);
}

// ---- Page 3: Submissions & grading split-pane --------------------------------------------------

function renderSubmissionsTab(body, params, state) {
  const exFilter = select([{ value: "", label: "All exercises" }], params.get("exercise") || "");
  const showFilter = select([
    { value: "latest", label: "Latest attempt only" },
    { value: "all", label: "All attempts" },
  ], "latest");
  const listHost = h("div", loading("Loading submissions..."));
  const reviewHost = h("div.split-main", emptyState("Select a submission to review."));

  body.append(
    h("div.split-pane",
      h("aside.split-side.card",
        h("div.card-body",
          h("div.two-cols.compact-filters",
            field("Exercise", exFilter),
            field("Show", showFilter)),
          listHost)),
      reviewHost));

  let allSubs = [];
  let exTitles = new Map();
  let selectedId = params.get("submission") ? Number(params.get("submission")) : null;

  function drawList() {
    if (!allSubs.length) {
      listHost.replaceChildren(emptyState("No submissions yet.", "Students submit solutions from the Exercises tab."));
      reviewHost.replaceChildren(emptyState("No submission selected."));
      return;
    }
    if (!allSubs.some((s) => s.id === selectedId)) selectedId = allSubs[0].id;

    const tbl = h("table.tbl.clickable-rows.compact-tbl",
      h("thead", h("tr", h("th", "Student"), h("th", "Submitted"), h("th", "Tests"), h("th", "Feedback"))),
      h("tbody", ...allSubs.map((s) => {
        const active = s.id === selectedId;
        const reviewed = s.review_status === "reviewed" || !!s.feedback || s.mark != null;
        return h("tr" + (active ? ".active-row" : ""), {
          onclick: () => { selectedId = s.id; drawList(); },
        },
          h("td", active ? h("strong", studentIdOf(s)) : studentIdOf(s)),
          h("td.muted", formatDate(s.submitted_at)),
          h("td", submissionStatusBadge(s, { short: true })),
          h("td.muted", reviewed ? "Reviewed" : "To review"));
      })));

    listHost.replaceChildren(h("div.table-wrap", tbl));
    loadReview(selectedId);
  }

  async function loadReview(id) {
    reviewHost.replaceChildren(loading("Loading submission..."));
    const res = await getSubmission(id, { role: "lecturer" });
    if (state.gone || selectedId !== id) return;
    if (!res.ok) {
      reviewHost.replaceChildren(errorBox("Could not load submission: " + res.error, () => loadReview(id)));
      return;
    }
    drawReview(res.data);
  }

  function drawReview(sub) {
    const results = sub.results || [];
    const passed = sub.passed ?? results.filter((r) => r.passed).length;
    const total = sub.total ?? results.length;
    const maxMark = sub.max_mark ?? 100;
    const suggested = sub.score != null ? sub.score : (total ? Math.round((passed / total) * maxMark * 10) / 10 : 0);

    const resultsHost = h("div", resultsTable(results, { showHidden: true }));
    const runMeta = h("span.muted", `Last run ${formatDate(sub.graded_at || sub.submitted_at)} · ${passed} of ${total} passed`);

    const rerunBtn = button("Run tests again", {
      variant: "ghost",
      onClick: async () => {
        rerunBtn.disabled = true;
        rerunBtn.textContent = "Running...";
        const res = await retestSubmission(sub.id, (done, tot) => {
          rerunBtn.textContent = `Running (${done}/${tot})...`;
        });
        rerunBtn.disabled = false;
        rerunBtn.textContent = "Run tests again";
        if (state.gone) return;
        if (!res.ok) return toast("Could not re-run: " + res.error, "bad");
        const row = allSubs.find((s) => s.id === sub.id);
        if (row) Object.assign(row, res.data);
        toast("Tests re-run");
        drawList();
      },
    });

    const fbIn = textarea({ value: sub.feedback || "", rows: 3, placeholder: "Write feedback" });
    const markIn = input({
      type: "number",
      step: "any",
      min: "0",
      max: String(maxMark),
      value: sub.mark != null ? String(sub.mark) : String(suggested),
      placeholder: `0 – ${maxMark}`,
    });
    markIn.classList.add("mark-input");

    const saveBtn = button("Save feedback", {
      variant: "primary",
      onClick: async () => {
        const val = markIn.value.trim();
        const num = val === "" ? null : Number(val);
        if (num != null && (!Number.isFinite(num) || num < 0 || num > maxMark)) {
          return toast(`Mark must be between 0 and ${maxMark}`, "warn");
        }
        saveBtn.disabled = true;
        const res = await saveFeedback(sub.id, { mark: num, feedback: fbIn.value.trim() });
        saveBtn.disabled = false;
        if (state.gone) return;
        if (!res.ok) return toast("Could not save feedback: " + res.error, "bad");
        const row = allSubs.find((s) => s.id === sub.id);
        if (row) Object.assign(row, res.data);
        toast("Feedback saved");
        drawList();
      },
    });

    const qid = questionIdOf(sub);
    const exTitle = sub.exercise_title || exTitles.get(qid) || `Question #${qid}`;
    const title = `${studentIdOf(sub)} · ${exTitle} · attempt ${attemptOf(sub)}`;

    reviewHost.replaceChildren(
      card(
        h("div.detail-head",
          h("h2.detail-title", title),
          languageBadge(sub.language)),
        h("div.muted.small-note", "Submitted code (read-only)"),
        h("pre.console.snippet", sub.source_code || ""),
        h("div.test-results-box",
          h("div.section-head", runMeta, rerunBtn),
          resultsHost),
        field("Feedback to student", fbIn),
        h("div.grade-row",
          field(`Mark (out of ${maxMark})`, h("div.row", markIn, h("span.muted.small-note", `Suggested from tests: ${suggested}`))),
          h("span.spacer"),
          saveBtn)));
  }

  async function loadSubmissions() {
    listHost.replaceChildren(loading("Loading submissions..."));
    const filter = {
      latest_only: showFilter.value === "latest",
      include_results: false,
    };
    if (exFilter.value) filter.question_id = exFilter.value;
    const subRes = await listSubmissions(filter);
    if (state.gone) return;
    if (!subRes.ok) {
      listHost.replaceChildren(errorBox("Could not load submissions: " + subRes.error, loadSubmissions));
      return;
    }
    allSubs = subRes.data || [];
    drawList();
  }

  async function init() {
    const exRes = await listExercises();
    if (state.gone) return;
    exTitles = new Map((exRes.data || []).map((e) => [e.id, e.title]));
    const wantedEx = params.get("exercise") || "";
    exFilter.replaceChildren(
      h("option", { value: "" }, "All exercises"),
      ...(exRes.data || []).map((e) => h("option", { value: String(e.id) }, e.title)));
    exFilter.value = wantedEx;
    await loadSubmissions();
  }

  exFilter.addEventListener("change", loadSubmissions);
  showFilter.addEventListener("change", loadSubmissions);
  init();
}
