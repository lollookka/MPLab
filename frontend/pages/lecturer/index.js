// Lecturer page (aligned with Group 4 /api/questions & Group 6 /api/submissions):
//   #/lecturer                      -> Questions & test cases split-pane
//   #/lecturer?tab=submissions      -> Submissions & grading split-pane
import { h } from "../../js/dom.js";
import { navigate } from "../../js/router.js";
import { LANGUAGES } from "../../js/languages.js";
import {
  badge, button, card, confirmDialog, emptyState, errorBox, field, input, loading, select, textarea, toast,
} from "../../js/ui.js";
import {
  archiveQuestion, dataMode, deleteQuestion, getQuestion, getSubmission, listQuestions, listSubmissions,
  resetDemoData, retestSubmission, saveFeedback, saveQuestion, unarchiveQuestion,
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

function extractValidationErrors(data) {
  const list = Array.isArray(data) ? data
    : Array.isArray(data?.errors) ? data.errors
    : Array.isArray(data?.detail) ? data.detail
    : [];
  return list.filter((e) => e && typeof e.message === "string");
}

// ---- Page 4: Questions & test cases split-pane -------------------------------------------------

function renderQuestionsTab(body, params, state) {
  const newBtn = button("+ New question", { variant: "primary", onClick: () => openEditor(null) });
  newBtn.classList.add("full-width-btn");
  const showArchivedIn = h("input", { type: "checkbox", id: "show-archived" });
  const showArchivedRow = h("label.inline-check.small-note", { for: "show-archived" }, showArchivedIn, " Show archived");
  const listHost = h("div.side-list", loading("Loading questions..."));
  const editorHost = h("div.split-main", loading("Select a question..."));

  body.append(
    h("div.split-pane",
      h("aside.split-side.card", h("div.card-body", newBtn, showArchivedRow, listHost)),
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
      const archived = Boolean(e.is_archived);
      return h("button.side-item" + (e.id === selectedId ? ".active" : ""), {
        type: "button",
        onclick: () => openEditor(e.id),
      },
        h("strong.side-item-title", e.title),
        h("div.row",
          languageBadge(e.language),
          h("span.muted.small-note", `${count} test${count === 1 ? "" : "s"}`),
          e.max_mark != null ? h("span.muted.small-note", `${e.max_mark}m`) : null,
          badge(archived ? "Archived" : "Active", archived ? "muted" : "ok")));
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
        max_mark: 10,
        is_archived: false,
        description: "",
        test_cases: [{ stdin: "", expected_stdout: "", is_hidden: false, sort_order: 1 }],
      };
    } else {
      editorHost.replaceChildren(loading("Loading question..."));
      const res = await getQuestion(id, { include_hidden: true });
      if (state.gone) return;
      if (!res.ok) {
        editorHost.replaceChildren(errorBox("Could not load question: " + res.error, () => openEditor(id)));
        return;
      }
      ex = structuredClone(res.data);
      if (!ex.test_cases || !ex.test_cases.length) {
        ex.test_cases = [{ stdin: "", expected_stdout: "", is_hidden: false, sort_order: 1 }];
      }
    }

    const titleIn = input({ value: ex.title || "", placeholder: "e.g. Sum of two numbers" });
    // Group 4 & 6 v1: language must be one of the 10 lowercase API_SPEC §4 values (no "any")
    const langOpts = LANGUAGES.map((l) => ({ value: l.id, label: l.name }));
    const langSel = select(langOpts, ex.language || "java");
    const maxMarkIn = input({
      type: "number",
      min: "1",
      step: "1",
      value: ex.max_mark != null ? String(ex.max_mark) : "10",
      placeholder: "e.g. 10",
    });
    const descIn = textarea({ value: ex.description || "", rows: 3, placeholder: "Describe the task and input/output format..." });

    const fieldErrors = {
      title: h("div.weak.small-note", { hidden: true }),
      language: h("div.weak.small-note", { hidden: true }),
      max_mark: h("div.weak.small-note", { hidden: true }),
      description: h("div.weak.small-note", { hidden: true }),
      test_cases: h("div.weak.small-note", { hidden: true }),
      general: h("div.weak.small-note", { hidden: true }),
    };

    function clearFieldErrors() {
      for (const el of Object.values(fieldErrors)) {
        el.textContent = "";
        el.hidden = true;
      }
    }

    function showFieldErrors(errors) {
      clearFieldErrors();
      const generalMsgs = [];
      for (const err of errors) {
        const key = String(err.field || "").split(".")[0];
        if (key && Object.hasOwn(fieldErrors, key) && key !== "general") {
          const el = fieldErrors[key];
          el.textContent = el.textContent ? `${el.textContent} · ${err.message}` : err.message;
          el.hidden = false;
        } else {
          generalMsgs.push(err.field ? `${err.field}: ${err.message}` : err.message);
        }
      }
      if (generalMsgs.length) {
        fieldErrors.general.textContent = generalMsgs.join(" · ");
        fieldErrors.general.hidden = false;
      }
    }

    const rows = (ex.test_cases || [])
      .slice()
      .sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))
      .map((t, i) => ({
        id: t.id ?? null,
        stdin: t.stdin ?? t.input ?? "",
        expected_stdout: t.expected_stdout ?? t.expected_output ?? "",
        is_hidden: Boolean(t.is_hidden ?? t.hidden),
        sort_order: i + 1,
      }));

    const tbody = h("tbody");

    function drawTestRows() {
      tbody.replaceChildren(...rows.map((r, i) => {
        const inBox = input({ value: r.stdin, placeholder: "stdin" });
        inBox.classList.add("mono-input");
        inBox.addEventListener("input", () => { r.stdin = inBox.value; });

        const outBox = input({ value: r.expected_stdout, placeholder: "expected stdout" });
        outBox.classList.add("mono-input");
        outBox.addEventListener("input", () => { r.expected_stdout = outBox.value; });

        const visSel = select([
          { value: "yes", label: "Yes (sample)" },
          { value: "no", label: "No (hidden)" },
        ], r.is_hidden ? "no" : "yes", (v) => { r.is_hidden = v === "no"; });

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
        rows.push({ id: null, stdin: "", expected_stdout: "", is_hidden: true, sort_order: rows.length + 1 });
        drawTestRows();
      },
    });

    async function persist() {
      clearFieldErrors();
      const localErrors = [];
      const title = titleIn.value.trim();
      if (!title) localErrors.push({ field: "title", message: "Please enter a question title." });
      const maxMark = Number(maxMarkIn.value.trim());
      if (!Number.isInteger(maxMark) || maxMark <= 0) {
        localErrors.push({ field: "max_mark", message: "Max mark must be a positive whole number." });
      }
      if (!rows.length) {
        localErrors.push({ field: "test_cases", message: "Add at least one test case." });
      }
      if (localErrors.length) {
        showFieldErrors(localErrors);
        return toast(localErrors[0].message, "warn");
      }

      const payload = {
        id: ex.id,
        title,
        language: langSel.value,
        max_mark: maxMark,
        description: descIn.value.trim(),
        is_archived: Boolean(ex.is_archived),
        test_cases: rows.map((r, i) => ({
          ...(r.id != null ? { id: r.id } : {}),
          stdin: r.stdin,
          expected_stdout: r.expected_stdout,
          is_hidden: Boolean(r.is_hidden),
          sort_order: i + 1,
        })),
      };
      const saved = await saveQuestion(payload);
      if (state.gone) return;
      if (!saved.ok) {
        const errs = extractValidationErrors(saved.data);
        if (errs.length) showFieldErrors(errs);
        return toast("Could not save: " + (errs[0]?.message || saved.error), "bad");
      }
      toast(ex.id ? "Question updated" : "Question created");
      await reload(saved.data?.id ?? ex.id);
    }

    const archiveBtn = ex.id
      ? button(ex.is_archived ? "Unarchive question" : "Archive question", {
          variant: "ghost",
          onClick: async () => {
            const action = ex.is_archived ? unarchiveQuestion : archiveQuestion;
            const res = await action(ex.id);
            if (state.gone) return;
            if (!res.ok) return toast("Could not update archive status: " + res.error, "bad");
            toast(ex.is_archived ? "Question unarchived" : "Question archived");
            await reload(ex.id);
          },
        })
      : null;

    const delBtn = ex.id
      ? button("Delete question", {
          variant: "ghost",
          onClick: async () => {
            const yes = await confirmDialog({
              title: `Delete "${ex.title}"?`,
              text: "Permanent deletion is only allowed if no submissions reference this question. Use Archive instead to keep existing submissions intact.",
              confirmLabel: "Delete",
              danger: true,
            });
            if (!yes) return;
            const d = await deleteQuestion(ex.id);
            if (!d.ok) return toast("Could not delete: " + d.error, "bad");
            toast("Question deleted");
            await reload(null);
          },
        })
      : null;
    if (delBtn) delBtn.classList.add("btn-danger-outline");

    const saveBtn = button(ex.id ? "Save changes" : "Create question", { variant: "primary", onClick: persist });

    editorHost.replaceChildren(
      card(
        ex.is_archived
          ? h("div.row", badge("Archived", "muted"), h("span.muted.small-note", "Archived questions are hidden from new student submissions."))
          : null,
        h("div.two-cols",
          field("Title", h("div", titleIn, fieldErrors.title)),
          field("Required language", h("div", langSel, fieldErrors.language))),
        field("Max mark (positive integer, equal weight per test)", h("div", maxMarkIn, fieldErrors.max_mark)),
        field("Description shown to students", h("div", descIn, fieldErrors.description)),
        h("div.section-head",
          h("h3", "Test cases"),
          addTestBtn),
        fieldErrors.test_cases,
        h("div.table-wrap",
          h("table.tbl",
            h("thead", h("tr",
              h("th", "#"), h("th", "Input (stdin)"), h("th", "Expected stdout"),
              h("th", "Visible to students"), h("th", ""))),
            tbody)),
        fieldErrors.general,
        h("div.form-actions.editor-footer",
          delBtn,
          archiveBtn,
          h("span.spacer"),
          saveBtn)));
  }

  async function reload(selectAfter) {
    const res = await listQuestions({ include_archived: showArchivedIn.checked });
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

  showArchivedIn.addEventListener("change", () => reload(selectedId));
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
    const exRes = await listQuestions({ include_archived: true });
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
