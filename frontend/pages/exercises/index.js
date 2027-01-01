// Student Exercises page (aligned with Group 4 /api/questions & Group 6 /api/submissions):
//   #/exercises                      -> Exercises split-pane (list + detail + editor + latest submission)
//   #/exercises?id=1                 -> Exercises split-pane with question 1 selected
//   #/exercises?tab=submissions      -> My submissions split-pane (history table + submission detail)
import { h, store } from "../../js/dom.js";
import { navigate } from "../../js/router.js";
import { LANGUAGES, languageById } from "../../js/languages.js";
import { createCodePanel } from "../../js/code-panel.js";
import {
  button, card, emptyState, errorBox, field, input, keepFocus, loading, rowButton, select, toast,
} from "../../js/ui.js";
import {
  dataMode, getQuestion, getSubmission, listQuestions, listSubmissions, resetDemoData, submitSolution,
} from "../shared/data.js";
import {
  demoBanner, formatDate, isHiddenResult, languageBadge, submissionErrorSummary, submissionOutcome,
  submissionStatusBadge, testPills,
} from "../shared/results.js";

export default {
  render(container, params) {
    // reloadForStudent is set by the open tab: what to refresh when the student changes their name
    const pageState = { gone: false, panel: null, reloadForStudent: () => {} };
    const activeTab = params.get("tab") === "submissions" ? "submissions" : "exercises";

    const bannerHost = h("div");
    const pageTabs = renderPageTabs(activeTab, () => pageState.reloadForStudent());
    const pageBody = h("div");
    container.append(bannerHost, pageTabs, pageBody);

    dataMode().then((currentMode) => {
      if (currentMode === "demo" && !pageState.gone) {
        bannerHost.append(demoBanner(() => { resetDemoData(); toast("Demo data reset"); navigate("exercises", { r: Date.now() }); }));
      }
    });

    if (activeTab === "submissions") renderSubmissionsTab(pageBody, pageState);
    else renderExercisesTab(pageBody, params, pageState);

    return () => {
      pageState.gone = true;
      if (pageState.panel) pageState.panel.destroy();
    };
  },
};

const studentId = () => (store.get("studentName", "") || "").trim();
const questionIdOf = (submission) => submission.question_id ?? submission.exercise_id;
const attemptOf = (submission) => submission.attempt_number ?? submission.attempt ?? 1;

function formatMark(submission) {
  if (submission.mark == null || submission.mark === "") return "–";
  const maxMark = submission.max_mark ?? 100;
  return `${submission.mark} / ${maxMark}`;
}

function renderPageTabs(activeTabId, onNameChange) {
  const tabLink = (tabId, label, href) =>
    h("a.tab" + (activeTabId === tabId ? ".active" : ""), { href, "aria-current": activeTabId === tabId ? "page" : null }, label);

  const nameInput = input({
    value: studentId(),
    id: "student-name",
    placeholder: "Your name / matric no.",
    autocomplete: "name",
  });
  nameInput.classList.add("inline-name-input");
  nameInput.addEventListener("change", () => {
    store.set("studentName", nameInput.value.trim());
    onNameChange();
  });

  return h("div.subnav-bar",
    h("nav.tabs.page-tabs", { "aria-label": "Exercises" },
      tabLink("exercises", "Exercises", "#/exercises"),
      tabLink("submissions", "My submissions", "#/exercises?tab=submissions")),
    h("div.inline-name", h("label.muted", { for: "student-name" }, "Submitting as"), nameInput));
}

// ---- Page 1: Exercises split-pane --------------------------------------------------------------

function renderExercisesTab(pageBody, params, pageState) {
  const searchInput = input({ type: "search", placeholder: "Search exercises" });
  const listHost = h("div.side-list", loading("Loading exercises..."));
  const detailHost = h("div.split-main", loading("Select an exercise..."));

  pageBody.append(
    h("div.split-pane",
      h("aside.split-side.card",
        h("div.card-body",
          field("Search", searchInput),
          listHost)),
      detailHost));

  let exercises = [];
  let latestSubmissionByQuestion = new Map();
  let selectedId = params.get("id") ? Number(params.get("id")) : null;
  let showLatestSubmission = () => {}; // set when an exercise is opened
  let submissionIdToRestore = params.get("codeFrom") ? Number(params.get("codeFrom")) : null;

  function drawList() {
    const searchText = searchInput.value.trim().toLowerCase();
    const matchingExercises = exercises.filter((exercise) =>
      !searchText || exercise.title.toLowerCase().includes(searchText) || (exercise.description || "").toLowerCase().includes(searchText));

    if (!matchingExercises.length) {
      listHost.replaceChildren(emptyState(exercises.length ? "No matching exercises." : "No published exercises yet."));
      return;
    }
    keepFocus(listHost, () => listHost.replaceChildren(...matchingExercises.map((exercise) => {
      const latestSubmission = latestSubmissionByQuestion.get(exercise.id);
      const isSelected = exercise.id === selectedId;
      return h("button.side-item" + (isSelected ? ".active" : ""), {
        type: "button",
        dataset: { rowId: String(exercise.id) },
        "aria-current": isSelected ? "true" : null,
        onclick: () => selectExercise(exercise.id),
      },
        h("strong.side-item-title", exercise.title),
        h("div.row", languageBadge(exercise.language), submissionStatusBadge(latestSubmission)));
    })));
  }

  async function selectExercise(id, submissionToRestore = null) {
    selectedId = id;
    drawList();
    if (pageState.panel) {
      pageState.panel.destroy();
      pageState.panel = null;
    }
    detailHost.replaceChildren(loading("Loading exercise..."));

    const response = await getQuestion(id, { include_hidden: false });
    if (pageState.gone || selectedId !== id) return; // another exercise was opened meanwhile
    if (!response.ok) {
      detailHost.replaceChildren(errorBox("Could not load exercise: " + response.error, () => selectExercise(id)));
      return;
    }
    const exercise = response.data;
    const visibleTests = (exercise.test_cases || []).filter((testCase) => !testCase.is_hidden);
    // Group 4 doesn't send hidden_test_count (yet), so the real number of tests may be unknown.
    const hiddenCount = exercise.hidden_test_count ?? null;
    const totalTests = visibleTests.length + Number(hiddenCount ?? 0);
    const testCountText = hiddenCount === null ? "all test cases" : `all ${totalTests} test case${totalTests === 1 ? "" : "s"}`;
    const firstSampleTest = visibleTests[0] || null;
    const draftKey = `draft.exercise.${exercise.id}`;
    const initialLanguageId = (submissionToRestore && submissionToRestore.language) || exercise.language || "java";
    const initialCode = (submissionToRestore && submissionToRestore.source_code)
      || store.get(draftKey)
      || languageById(initialLanguageId).template;

    const sampleBlock = visibleTests.length
      ? h("div.stack",
          ...visibleTests.map((testCase, index) => h("div.sample-grid",
            h("div.sample-box",
              h("div.muted", visibleTests.length > 1 ? `Sample input ${index + 1}` : "Sample input"),
              h("pre.cell-pre", testCase.stdin || "(empty)")),
            h("div.sample-box",
              h("div.muted", visibleTests.length > 1 ? `Sample output ${index + 1}` : "Sample output"),
              testCase.expected_stdout === undefined
                ? h("div.muted", "Not provided")
                : h("pre.cell-pre", testCase.expected_stdout || "(empty)")))))
      : null;

    const testSummary = hiddenCount === null
      ? `${visibleTests.length} sample test${visibleTests.length === 1 ? "" : "s"}`
      : hiddenCount > 0
      ? `${visibleTests.length} sample · ${hiddenCount} hidden test${hiddenCount === 1 ? "" : "s"}`
      : `${totalTests} test case${totalTests === 1 ? "" : "s"}`;

    const detailCard = card({ body: [
      h("div.detail-head",
        h("div",
          h("h2.detail-title", exercise.title),
          h("p.task-text", exercise.description || "")),
        h("div.row.detail-pills",
          h("span.pill.lang-pill", `Required: ${languageById(initialLanguageId).name}`),
          exercise.max_mark != null ? h("span.pill", `Max mark: ${exercise.max_mark}`) : null,
          h("span.pill", testSummary))),
      sampleBlock,
    ] });

    const editorWrap = h("div");
    const progressLine = h("div.muted.small-note", { role: "status" });
    const latestHost = h("div");

    let chosenLanguageId = initialLanguageId;
    const languagePicker = !exercise.language
      ? h("div.row.lang-choose",
          field("Language", select(LANGUAGES.map((language) => ({ value: language.id, label: language.name })), chosenLanguageId, {
            onchange: (event) => {
              chosenLanguageId = event.target.value;
              if (pageState.panel) pageState.panel.setLanguage(chosenLanguageId);
            },
          })))
      : null;

    const helperNote = h("p.muted.small-note",
      `Run only tries the code. Submit saves your solution and runs ${testCountText}.`);

    detailHost.replaceChildren(detailCard, h("div.stack", languagePicker, editorWrap, helperNote, progressLine, latestHost));

    pageState.panel = createCodePanel(editorWrap, {
      language: chosenLanguageId,
      code: initialCode,
      height: 270,
      submitLabel: "Submit solution",
      onChange: (code) => store.set(draftKey, code),
      onSubmit: async (code, languageId) => {
        const currentStudentId = studentId();
        if (!currentStudentId) {
          toast("Enter your name or matric number before submitting", "warn");
          document.getElementById("student-name").focus();
          return;
        }
        store.set(draftKey, code);
        progressLine.textContent = "Running test cases...";
        const submissionResponse = await submitSolution(
          { exercise: exercise, student_id: currentStudentId, language: languageId, source_code: code },
          (completedCount, totalCount) => { progressLine.textContent = `Running test cases (${completedCount}/${totalCount})...`; });
        progressLine.textContent = "";
        if (pageState.gone || currentStudentId !== studentId()) return;
        if (!submissionResponse.ok) {
          toast("Submission failed: " + submissionResponse.error, "bad");
          return;
        }
        latestSubmissionByQuestion.set(exercise.id, submissionResponse.data);
        drawList();
        if (selectedId === exercise.id) renderLatestSubmission(latestHost, submissionResponse.data);
        toast("Solution submitted");
      },
    });
    if (firstSampleTest && firstSampleTest.stdin) pageState.panel.setStdin(firstSampleTest.stdin);

    showLatestSubmission = async () => {
      const currentSubmission = latestSubmissionByQuestion.get(exercise.id);
      if (!currentSubmission) return latestHost.replaceChildren();
      if (Array.isArray(currentSubmission.results)) return renderLatestSubmission(latestHost, currentSubmission);
      const fullSubmission = await getSubmission(currentSubmission.id, { role: "student" });
      // Ignore the answer if the student or the submission changed while we were waiting.
      if (pageState.gone || latestSubmissionByQuestion.get(exercise.id) !== currentSubmission) return;
      if (fullSubmission.ok) {
        latestSubmissionByQuestion.set(exercise.id, fullSubmission.data);
        renderLatestSubmission(latestHost, fullSubmission.data);
      }
    };
    await showLatestSubmission();
  }

  function renderLatestSubmission(host, submission) {
    const attemptLabel = `Attempt ${attemptOf(submission)} · ${formatDate(submission.submitted_at)}`;
    const reviewed = submission.review_status === "reviewed" || !!submission.feedback;
    const goToLine = pageState.panel ? pageState.panel.goToLine : undefined;
    host.replaceChildren(
      card({ body: [
        h("div.latest-head",
          h("strong", "Latest submission"),
          submissionStatusBadge(submission),
          h("span.muted", attemptLabel)),
        Array.isArray(submission.results) ? testPills(submission.results) : null,
        submissionErrorSummary(submission, { onGoToLine: goToLine }),
        h("div.latest-feedback.muted",
          "Lecturer feedback: ",
          reviewed ? h("span", submission.feedback || "Reviewed, no comment") : "Not reviewed yet"),
      ] }));
  }

  /** Latest attempt per exercise. Without a name we don't know whose submissions to ask for. */
  async function loadLatestSubmissions() {
    const currentStudentId = studentId();
    const response = currentStudentId
      ? await listSubmissions({ student_id: currentStudentId, latest_only: true })
      : { ok: true, data: [] };
    if (pageState.gone || currentStudentId !== studentId()) return;
    if (!response.ok) toast("Could not load your submissions: " + response.error, "warn");
    latestSubmissionByQuestion = new Map();
    for (const latestSubmission of (response.data || [])) {
      const questionId = questionIdOf(latestSubmission);
      if (!latestSubmissionByQuestion.has(questionId)) latestSubmissionByQuestion.set(questionId, latestSubmission);
    }
  }

  // Only refreshes the badges and results, so the code in the editor is kept.
  pageState.reloadForStudent = async () => {
    await loadLatestSubmissions();
    if (pageState.gone) return;
    drawList();
    showLatestSubmission();
  };

  async function loadExercises() {
    const [questionsResponse] = await Promise.all([listQuestions({ include_archived: false }), loadLatestSubmissions()]);
    if (pageState.gone) return;
    if (!questionsResponse.ok) {
      listHost.replaceChildren(errorBox("Could not load exercises: " + questionsResponse.error, loadExercises));
      return;
    }
    exercises = (questionsResponse.data || []).filter((exercise) => !exercise.is_archived);
    if (!exercises.length) {
      drawList();
      detailHost.replaceChildren(emptyState("No exercises published yet.", "Ask your lecturer to publish an exercise."));
      return;
    }
    const exerciseToOpen = exercises.some((exercise) => exercise.id === selectedId) ? selectedId : exercises[0].id;
    let submissionToRestore = null;
    if (submissionIdToRestore) {
      const fullSubmission = await getSubmission(submissionIdToRestore, { role: "student" });
      if (fullSubmission.ok) submissionToRestore = fullSubmission.data;
      submissionIdToRestore = null;
    }
    selectExercise(exerciseToOpen, submissionToRestore);
  }

  searchInput.addEventListener("input", drawList);
  loadExercises();
}

// ---- Page 2: My submissions split-pane ---------------------------------------------------------

function renderSubmissionsTab(pageBody, pageState) {
  const exerciseFilter = select([{ value: "", label: "All exercises" }], "");
  const statusFilter = select([
    { value: "", label: "Any status" },
    { value: "passed", label: "Passed" },
    { value: "partial", label: "Partial" },
    { value: "failed", label: "Failed" },
    { value: "compile_error", label: "Compile error" },
    { value: "not_tested", label: "Not tested" },
  ], "");
  const tableHost = h("div", loading("Loading submissions..."));
  const detailHost = h("aside.split-detail", emptyState("Select a submission to see details."));

  pageBody.append(
    h("div.split-pane.split-wide-left",
      h("section.card.split-main",
        h("div.card-body",
          h("div.filters",
            field("Exercise", exerciseFilter),
            field("Status", statusFilter)),
          tableHost)),
      detailHost));

  let submissions = [];
  let exerciseTitles = new Map();
  let selectedId = null;

  function drawTable() {
    if (!submissions.length) {
      tableHost.replaceChildren(!studentId()
        ? emptyState("Whose submissions?", "Enter your name or matric number at the top of the page.")
        : exerciseFilter.value || statusFilter.value
          ? emptyState("No submissions match these filters.")
          : emptyState("No submissions yet.", "Submit a solution from the Exercises tab to see it here."));
      detailHost.replaceChildren(emptyState("No submission selected."));
      return;
    }
    if (!submissions.some((submission) => submission.id === selectedId)) selectedId = submissions[0].id;

    const submissionsTable = h("table.tbl.clickable-rows",
      h("thead", h("tr",
        h("th", "Exercise"), h("th", "Language"), h("th", "Submitted"),
        h("th", "Tests"), h("th", "Mark"), h("th", "Feedback"))),
      h("tbody", ...submissions.map((submission) => {
        const isSelected = submission.id === selectedId;
        const questionId = questionIdOf(submission);
        const title = submission.exercise_title || exerciseTitles.get(questionId) || `Question #${questionId}`;
        const label = `${title} · attempt ${attemptOf(submission)}`;
        const reviewed = submission.review_status === "reviewed" || !!submission.feedback || submission.mark != null;
        return h("tr" + (isSelected ? ".active-row" : ""), {
          onclick: () => { selectedId = submission.id; drawTable(); },
        },
          h("td", rowButton(label, { rowId: submission.id, isSelected })),
          h("td", languageById(submission.language).name),
          h("td.muted", formatDate(submission.submitted_at)),
          h("td", submissionStatusBadge(submission, { short: true })),
          h("td", formatMark(submission)),
          h("td.muted", reviewed ? "Reviewed" : "Not reviewed"));
      })));

    keepFocus(tableHost, () => tableHost.replaceChildren(h("div.table-wrap", submissionsTable)));
    loadDetail(selectedId);
  }

  async function loadDetail(id) {
    detailHost.replaceChildren(loading("Loading submission..."));
    const response = await getSubmission(id, { role: "student" });
    if (pageState.gone || selectedId !== id) return;
    if (!response.ok) {
      detailHost.replaceChildren(errorBox("Could not load submission: " + response.error, () => loadDetail(id)));
      return;
    }
    const submission = response.data;
    const questionId = questionIdOf(submission);
    const title = submission.exercise_title || exerciseTitles.get(questionId) || `Question #${questionId}`;
    const results = submission.results || [];
    const shownTests = results.slice(0, 3);
    const remainingTestCount = results.length - shownTests.length;

    const testList = h("div.sub-test-list",
      h("div.muted.small-note", "Test results"),
      ...shownTests.map((result, index) => {
        const testNumber = result.test_index ?? (index + 1);
        const testInput = result.stdin ?? result.input;
        const preview = isHiddenResult(result) ? "Hidden test" : testInput == null ? null : JSON.stringify(testInput);
        const executionStatus = result.execute_status ?? result.status;
        const verdict = result.passed ? h("span.good", "Passed")
          : h("span.weak", executionStatus && executionStatus !== "success" ? executionStatus.replace(/_/g, " ") : "Failed");
        return h("div.sub-test-row", h("span", `Test ${testNumber}` + (preview ? ` · ${preview}` : "")), verdict);
      }),
      remainingTestCount > 0 ? h("div.muted.small-note", `+ ${remainingTestCount} more`) : null);

    const markLabel = submission.mark != null ? ` · Mark ${formatMark(submission)}` : "";
    const feedbackBox = h("div.sub-fb-box",
      h("div.muted.small-note", `Lecturer feedback${markLabel}`),
      h("p", submission.feedback || (submission.review_status === "reviewed" ? "Reviewed, no comment." : "Not reviewed yet.")));

    const viewCodeButton = button("View submitted code", {
      variant: "ghost",
      onClick: () => navigate("exercises", { id: questionId, codeFrom: submission.id }),
    });

    detailHost.replaceChildren(
      card({ body: [
        h("div.latest-head",
          h("h2.detail-sub-title", title),
          h("span.spacer"),
          submissionStatusBadge(submission)),
        testList,
        submissionErrorSummary(submission),
        feedbackBox,
        h("div", viewCodeButton),
      ] }));
  }

  async function loadSubmissions() {
    tableHost.replaceChildren(loading("Loading submissions..."));
    const currentStudentId = studentId();
    if (!currentStudentId) {
      submissions = [];
      drawTable();
      return;
    }
    const filter = { include_results: false, student_id: currentStudentId };
    if (exerciseFilter.value) filter.question_id = exerciseFilter.value;
    const submissionsResponse = await listSubmissions(filter);
    if (pageState.gone || currentStudentId !== studentId()) return;
    if (!submissionsResponse.ok) {
      tableHost.replaceChildren(errorBox("Could not load submissions: " + submissionsResponse.error, loadSubmissions));
      return;
    }
    // Passed/partial/failed are our own words for the counts, so that filter runs here, not on the server.
    submissions = (submissionsResponse.data || [])
      .filter((submission) => !statusFilter.value || submissionOutcome(submission) === statusFilter.value);
    drawTable();
  }

  async function loadPage() {
    const questionsResponse = await listQuestions({ include_archived: true });
    if (pageState.gone) return;
    exerciseTitles = new Map((questionsResponse.data || []).map((exercise) => [exercise.id, exercise.title]));
    exerciseFilter.replaceChildren(
      h("option", { value: "" }, "All exercises"),
      ...(questionsResponse.data || []).map((exercise) => h("option", { value: String(exercise.id) }, exercise.title)));
    await loadSubmissions();
  }

  pageState.reloadForStudent = loadSubmissions;
  exerciseFilter.addEventListener("change", loadSubmissions);
  statusFilter.addEventListener("change", loadSubmissions);
  loadPage();
}
