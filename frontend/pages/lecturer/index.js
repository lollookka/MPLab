// Lecturer page (aligned with Group 4 /api/questions & Group 6 /api/submissions):
//   #/lecturer                      -> Questions & test cases split-pane
//   #/lecturer?tab=submissions      -> Submissions & grading split-pane
import { h } from "../../js/dom.js";
import { navigate } from "../../js/router.js";
import { LANGUAGES } from "../../js/languages.js";
import {
  badge, button, card, confirmDialog, emptyState, errorBox, field, input, keepFocus, loading, rowButton, select, textarea,
  toast,
} from "../../js/ui.js";
import {
  archiveQuestion, dataMode, deleteQuestion, getQuestion, getSubmission, listQuestions, listSubmissions,
  resetDemoData, retestSubmission, saveFeedback, saveQuestion, unarchiveQuestion,
} from "../shared/data.js";
import {
  demoBanner, formatDate, languageBadge, resultsTable, submissionErrorSummary, submissionStatusBadge,
} from "../shared/results.js";

export default {
  render(container, params) {
    const pageState = { gone: false };
    const activeTab = params.get("tab") === "submissions" ? "submissions" : "questions";

    const bannerHost = h("div");
    const tabLink = (tabId, label, href) =>
      h("a.tab" + (activeTab === tabId ? ".active" : ""), { href, "aria-current": activeTab === tabId ? "page" : null }, label);
    const tabBar = h("div.subnav-bar",
      h("nav.tabs.page-tabs", { "aria-label": "Lecturer" },
        tabLink("questions", "Questions & test cases", "#/lecturer"),
        tabLink("submissions", "Submissions & grading", "#/lecturer?tab=submissions")));
    const pageBody = h("div");
    container.append(bannerHost, tabBar, pageBody);

    dataMode().then((currentMode) => {
      if (currentMode === "demo" && !pageState.gone) {
        bannerHost.append(demoBanner(() => { resetDemoData(); toast("Demo data reset"); navigate("lecturer", { r: Date.now() }); }));
      }
    });

    if (activeTab === "submissions") renderSubmissionsTab(pageBody, params, pageState);
    else renderQuestionsTab(pageBody, params, pageState);

    return () => { pageState.gone = true; };
  },
};

const studentIdOf = (submission) => submission.student_id ?? submission.student ?? "Student";
const questionIdOf = (submission) => submission.question_id ?? submission.exercise_id;
const attemptOf = (submission) => submission.attempt_number ?? submission.attempt ?? 1;

function extractValidationErrors(data) {
  const errorList = Array.isArray(data) ? data
    : Array.isArray(data?.errors) ? data.errors
    : Array.isArray(data?.detail) ? data.detail
    : [];
  return errorList.filter((validationError) => validationError && typeof validationError.message === "string");
}

// ---- Page 4: Questions & test cases split-pane -------------------------------------------------

function renderQuestionsTab(pageBody, params, pageState) {
  const newQuestionButton = button("+ New question", { variant: "primary", onClick: () => openEditor(null) });
  newQuestionButton.classList.add("full-width-btn");
  const showArchivedCheckbox = h("input", { type: "checkbox", id: "show-archived" });
  const showArchivedRow = h("label.inline-check.small-note", { for: "show-archived" }, showArchivedCheckbox, " Show archived");
  const listHost = h("div.side-list", loading("Loading questions..."));
  const editorHost = h("div.split-main", loading("Select a question..."));

  pageBody.append(
    h("div.split-pane",
      h("aside.split-side.card", h("div.card-body", newQuestionButton, showArchivedRow, listHost)),
      editorHost));

  let questions = [];
  let selectedId = params.get("edit") && params.get("edit") !== "new" ? Number(params.get("edit")) : null;

  function drawList() {
    if (!questions.length) {
      listHost.replaceChildren(emptyState("No questions yet.", "Click + New question to add one."));
      return;
    }
    keepFocus(listHost, () => listHost.replaceChildren(...questions.map((question) => {
      // Group 4's list has no test cases and no count, so this can be unknown.
      const testCaseCount = question.test_case_count ?? question.test_cases?.length ?? null;
      const archived = Boolean(question.is_archived);
      return h("button.side-item" + (question.id === selectedId ? ".active" : ""), {
        type: "button",
        dataset: { rowId: String(question.id) },
        "aria-current": question.id === selectedId ? "true" : null,
        onclick: () => openEditor(question.id),
      },
        h("strong.side-item-title", question.title),
        h("div.row",
          languageBadge(question.language),
          testCaseCount !== null ? h("span.muted.small-note", `${testCaseCount} test${testCaseCount === 1 ? "" : "s"}`) : null,
          question.max_mark != null ? h("span.muted.small-note", `${question.max_mark}m`) : null,
          badge(archived ? "Archived" : "Active", archived ? "muted" : "ok")));
    })));
  }

  async function openEditor(id) {
    selectedId = id;
    drawList();

    let question;
    if (id == null) {
      question = {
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
      const response = await getQuestion(id, { include_hidden: true });
      if (pageState.gone || selectedId !== id) return; // another question was opened meanwhile
      if (!response.ok) {
        editorHost.replaceChildren(errorBox("Could not load question: " + response.error, () => openEditor(id)));
        return;
      }
      question = structuredClone(response.data);
      if (!question.test_cases || !question.test_cases.length) {
        question.test_cases = [{ stdin: "", expected_stdout: "", is_hidden: false, sort_order: 1 }];
      }
    }

    const titleInput = input({ value: question.title || "", placeholder: "e.g. Sum of two numbers" });
    // Group 4 & 6 v1: language must be one of the 10 lowercase API_SPEC §4 values (no "any")
    const languageOptions = LANGUAGES.map((language) => ({ value: language.id, label: language.name }));
    const languageSelect = select(languageOptions, question.language || "java");
    const maxMarkInput = input({
      type: "number",
      min: "1",
      step: "1",
      value: question.max_mark != null ? String(question.max_mark) : "10",
      placeholder: "e.g. 10",
    });
    const descriptionInput = textarea({ value: question.description || "", rows: 3, placeholder: "Describe the task and input/output format..." });

    const fieldControls = {
      title: titleInput, language: languageSelect, max_mark: maxMarkInput, description: descriptionInput,
    };
    const fieldErrors = {
      title: h("div.weak.small-note", { hidden: true }),
      language: h("div.weak.small-note", { hidden: true }),
      max_mark: h("div.weak.small-note", { hidden: true }),
      description: h("div.weak.small-note", { hidden: true }),
      test_cases: h("div.weak.small-note", { hidden: true }),
      general: h("div.weak.small-note", { hidden: true }),
    };

    function clearFieldErrors() {
      for (const errorElement of Object.values(fieldErrors)) {
        errorElement.textContent = "";
        errorElement.hidden = true;
      }
      for (const formControl of Object.values(fieldControls)) {
        formControl.removeAttribute("aria-invalid");
        formControl.removeAttribute("aria-describedby");
      }
    }

    function showFieldErrors(errors) {
      clearFieldErrors();
      const generalMessages = [];
      for (const validationError of errors) {
        // Group 4 names test-case fields "test_cases[1].is_hidden" (counted from 0)
        const [, fieldName = "", testCaseIndex] = /^(\w+)(?:\[(\d+)\])?/.exec(validationError.field || "") || [];
        const message = testCaseIndex === undefined ? validationError.message
          : `Test case ${Number(testCaseIndex) + 1}: ${validationError.field.split(".")[1] || ""} ${validationError.message}`;
        if (fieldName && Object.hasOwn(fieldErrors, fieldName) && fieldName !== "general") {
          const errorElement = fieldErrors[fieldName];
          errorElement.textContent = errorElement.textContent ? `${errorElement.textContent} · ${message}` : message;
          errorElement.hidden = false;
          if (fieldControls[fieldName]) {
            errorElement.id = fieldControls[fieldName].id + "-error";
            fieldControls[fieldName].setAttribute("aria-invalid", "true");
            fieldControls[fieldName].setAttribute("aria-describedby", errorElement.id);
          }
        } else {
          generalMessages.push(validationError.field ? `${validationError.field}: ${validationError.message}` : validationError.message);
        }
      }
      if (generalMessages.length) {
        fieldErrors.general.textContent = generalMessages.join(" · ");
        fieldErrors.general.hidden = false;
      }
      const firstInvalidControl = Object.values(fieldControls).find((formControl) => formControl.hasAttribute("aria-invalid"));
      if (firstInvalidControl) firstInvalidControl.focus();
    }

    const testCaseRows = (question.test_cases || [])
      .slice()
      .sort((testCaseA, testCaseB) => (testCaseA.sort_order ?? 0) - (testCaseB.sort_order ?? 0))
      .map((testCase, index) => ({
        id: testCase.id ?? null,
        stdin: testCase.stdin ?? testCase.input ?? "",
        expected_stdout: testCase.expected_stdout ?? testCase.expected_output ?? "",
        is_hidden: Boolean(testCase.is_hidden ?? testCase.hidden),
        sort_order: index + 1,
      }));

    const testCaseTableBody = h("tbody");

    function drawTestRows() {
      testCaseTableBody.replaceChildren(...testCaseRows.map((testCase, index) => {
        const stdinInput = input({ value: testCase.stdin, placeholder: "stdin", "aria-label": `Input for test case ${index + 1}` });
        stdinInput.classList.add("mono-input");
        stdinInput.addEventListener("input", () => { testCase.stdin = stdinInput.value; });

        const expectedOutputInput = input({ value: testCase.expected_stdout, placeholder: "expected stdout", "aria-label": `Expected output for test case ${index + 1}` });
        expectedOutputInput.classList.add("mono-input");
        expectedOutputInput.addEventListener("input", () => { testCase.expected_stdout = expectedOutputInput.value; });

        const visibilitySelect = select([
          { value: "yes", label: "Yes (sample)" },
          { value: "no", label: "No (hidden)" },
        ], testCase.is_hidden ? "no" : "yes", {
          "aria-label": `Test case ${index + 1} visible to students`,
          onchange: (event) => { testCase.is_hidden = event.target.value === "no"; },
        });

        const removeButton = button("Remove", {
          variant: "ghost",
          onClick: () => {
            if (testCaseRows.length <= 1) return toast("Keep at least one test case", "warn");
            testCaseRows.splice(index, 1);
            drawTestRows();
            addTestCaseButton.focus(); // the button that had the focus is gone
          },
        });
        removeButton.classList.add("link-danger");
        removeButton.setAttribute("aria-label", `Remove test case ${index + 1}`);

        return h("tr",
          h("td.muted", String(index + 1)),
          h("td", stdinInput),
          h("td", expectedOutputInput),
          h("td", visibilitySelect),
          h("td.align-right", removeButton));
      }));
    }
    drawTestRows();

    const addTestCaseButton = button("+ Add test case", {
      variant: "ghost",
      onClick: () => {
        testCaseRows.push({ id: null, stdin: "", expected_stdout: "", is_hidden: true, sort_order: testCaseRows.length + 1 });
        drawTestRows();
      },
    });

    async function validateAndSaveQuestion() {
      clearFieldErrors();
      const localErrors = [];
      const title = titleInput.value.trim();
      if (!title) localErrors.push({ field: "title", message: "Please enter a question title." });
      if (!descriptionInput.value.trim()) {
        localErrors.push({ field: "description", message: "Please describe the task." });
      }
      const maxMark = Number(maxMarkInput.value.trim());
      if (!Number.isInteger(maxMark) || maxMark <= 0) {
        localErrors.push({ field: "max_mark", message: "Max mark must be a positive whole number." });
      }
      if (!testCaseRows.length) {
        localErrors.push({ field: "test_cases", message: "Add at least one test case." });
      }
      if (localErrors.length) {
        showFieldErrors(localErrors);
        return toast(localErrors[0].message, "warn");
      }

      const payload = {
        id: question.id,
        title,
        language: languageSelect.value,
        max_mark: maxMark,
        description: descriptionInput.value.trim(),
        is_archived: Boolean(question.is_archived),
        test_cases: testCaseRows.map((testCase, index) => ({
          ...(testCase.id != null ? { id: testCase.id } : {}),
          stdin: testCase.stdin,
          expected_stdout: testCase.expected_stdout,
          is_hidden: Boolean(testCase.is_hidden),
          sort_order: index + 1,
        })),
      };
      saveButton.disabled = true; // a double click would create the question twice
      const saveResponse = await saveQuestion(payload);
      saveButton.disabled = false;
      if (pageState.gone) return;
      if (!saveResponse.ok) {
        const validationErrors = extractValidationErrors(saveResponse.data);
        if (validationErrors.length) showFieldErrors(validationErrors);
        return toast("Could not save: " + (validationErrors[0]?.message || saveResponse.error), "bad");
      }
      toast(question.id ? "Question updated" : "Question created");
      await reloadQuestions(saveResponse.data?.id ?? question.id);
    }

    const archiveButton = question.id
      ? button(question.is_archived ? "Unarchive question" : "Archive question", {
          variant: "ghost",
          onClick: async () => {
            const action = question.is_archived ? unarchiveQuestion : archiveQuestion;
            const response = await action(question.id);
            if (pageState.gone) return;
            if (!response.ok) return toast("Could not update archive status: " + response.error, "bad");
            toast(question.is_archived ? "Question unarchived" : "Question archived");
            await reloadQuestions(question.id);
          },
        })
      : null;

    // Group 4's question service uses an archive-first policy and refuses DELETE (HTTP 405),
    // so only show the Delete button in local demo mode.
    const isDemo = (await dataMode()) === "demo";
    if (pageState.gone) return;
    const deleteButton = question.id && isDemo
      ? button("Delete question", {
          variant: "ghost",
          onClick: async () => {
            const isConfirmed = await confirmDialog({
              title: `Delete "${question.title}"?`,
              text: "Permanent deletion is only allowed if no submissions reference this question. Use Archive instead to keep existing submissions intact.",
              confirmLabel: "Delete",
              danger: true,
            });
            if (!isConfirmed) return;
            const deleteResponse = await deleteQuestion(question.id);
            if (!deleteResponse.ok) return toast("Could not delete: " + deleteResponse.error, "bad");
            toast("Question deleted");
            await reloadQuestions(null);
          },
        })
      : null;
    if (deleteButton) deleteButton.classList.add("btn-danger-outline");

    const saveButton = button(question.id ? "Save changes" : "Create question", { variant: "primary", onClick: validateAndSaveQuestion });

    editorHost.replaceChildren(
      card({ body: [
        question.is_archived
          ? h("div.row", badge("Archived", "muted"), h("span.muted.small-note", "Archived questions are hidden from new student submissions."))
          : null,
        h("div.two-cols",
          field("Title", h("div", titleInput, fieldErrors.title)),
          field("Required language", h("div", languageSelect, fieldErrors.language))),
        field("Max mark (positive integer, equal weight per test)", h("div", maxMarkInput, fieldErrors.max_mark)),
        field("Description shown to students", h("div", descriptionInput, fieldErrors.description)),
        h("div.section-head",
          h("h2.detail-sub-title", "Test cases"),
          addTestCaseButton),
        fieldErrors.test_cases,
        h("div.table-wrap",
          h("table.tbl",
            h("thead", h("tr",
              h("th", "#"), h("th", "Input (stdin)"), h("th", "Expected stdout"),
              h("th", "Visible to students"), h("th", { "aria-label": "Actions" }))),
            testCaseTableBody)),
        fieldErrors.general,
        h("div.form-actions.editor-footer",
          deleteButton,
          archiveButton,
          h("span.spacer"),
          saveButton),
      ] }));
  }

  async function reloadQuestions(selectAfter) {
    const response = await listQuestions({ include_archived: showArchivedCheckbox.checked });
    if (pageState.gone) return;
    if (!response.ok) {
      listHost.replaceChildren(errorBox("Could not load questions: " + response.error, () => reloadQuestions(selectAfter)));
      return;
    }
    questions = response.data || [];
    if (!questions.length) {
      selectedId = null;
      drawList();
      openEditor(null);
      return;
    }
    const questionToOpen = selectAfter && questions.some((question) => question.id === selectAfter) ? selectAfter
      : selectedId && questions.some((question) => question.id === selectedId) ? selectedId : questions[0].id;
    openEditor(questionToOpen);
  }

  showArchivedCheckbox.addEventListener("change", () => reloadQuestions(selectedId));
  reloadQuestions(selectedId);
}

// ---- Page 3: Submissions & grading split-pane --------------------------------------------------

function renderSubmissionsTab(pageBody, params, pageState) {
  const exerciseFilter = select([{ value: "", label: "All exercises" }], params.get("exercise") || "");
  const attemptFilter = select([
    { value: "latest", label: "Latest attempt only" },
    { value: "all", label: "All attempts" },
  ], params.get("submission") ? "all" : "latest"); // a direct link may point at an older attempt
  const listHost = h("div", loading("Loading submissions..."));
  const reviewHost = h("div.split-main", emptyState("Select a submission to review."));

  pageBody.append(
    h("div.split-pane.split-submissions",
      h("aside.split-side.card",
        h("div.card-body",
          h("div.two-cols.compact-filters",
            field("Exercise", exerciseFilter),
            field("Show", attemptFilter)),
          listHost)),
      reviewHost));

  let submissions = [];
  let exerciseTitles = new Map();
  let selectedId = params.get("submission") ? Number(params.get("submission")) : null;

  function drawList() {
    if (!submissions.length) {
      listHost.replaceChildren(emptyState("No submissions yet.", "Students submit solutions from the Exercises tab."));
      reviewHost.replaceChildren(emptyState("No submission selected."));
      return;
    }
    if (!submissions.some((submission) => submission.id === selectedId)) selectedId = submissions[0].id;

    const submissionsTable = h("table.tbl.clickable-rows.compact-tbl",
      h("thead", h("tr", h("th", "Student"), h("th", "Submitted"), h("th", "Tests"), h("th", "Feedback"))),
      h("tbody", ...submissions.map((submission) => {
        const isSelected = submission.id === selectedId;
        const reviewed = submission.review_status === "reviewed" || !!submission.feedback || submission.mark != null;
        return h("tr" + (isSelected ? ".active-row" : ""), {
          onclick: () => { selectedId = submission.id; drawList(); },
        },
          h("td", rowButton(studentIdOf(submission), { rowId: submission.id, isSelected })),
          h("td.muted", formatDate(submission.submitted_at)),
          h("td", submissionStatusBadge(submission, { short: true })),
          h("td.muted", reviewed ? "Reviewed" : "To review"));
      })));

    keepFocus(listHost, () => listHost.replaceChildren(h("div.table-wrap", submissionsTable)));
    loadReview(selectedId);
  }

  async function loadReview(id) {
    reviewHost.replaceChildren(loading("Loading submission..."));
    const response = await getSubmission(id, { role: "lecturer" });
    if (pageState.gone || selectedId !== id) return;
    if (!response.ok) {
      reviewHost.replaceChildren(errorBox("Could not load submission: " + response.error, () => loadReview(id)));
      return;
    }
    drawReview(response.data);
  }

  function drawReview(submission) {
    const results = submission.results || [];
    const passed = submission.passed ?? results.filter((result) => result.passed).length;
    const total = submission.total ?? results.length;
    const maxMark = submission.max_mark ?? 100;
    const suggested = submission.score != null ? submission.score : (total ? Math.round((passed / total) * maxMark * 10) / 10 : 0);

    const resultsHost = h("div", resultsTable(results, { showHidden: true }));
    const runMeta = h("span.muted", `Last run ${formatDate(submission.graded_at || submission.submitted_at)} · ${passed} of ${total} passed`);

    const rerunButton = button("Run tests again", {
      variant: "ghost",
      onClick: async () => {
        rerunButton.disabled = true;
        rerunButton.textContent = "Running...";
        const response = await retestSubmission(submission.id, (completedCount, totalCount) => {
          rerunButton.textContent = `Running (${completedCount}/${totalCount})...`;
        });
        rerunButton.disabled = false;
        rerunButton.textContent = "Run tests again";
        if (pageState.gone) return;
        if (!response.ok) return toast("Could not re-run: " + response.error, "bad");
        const submissionRow = submissions.find((candidate) => candidate.id === submission.id);
        if (submissionRow) Object.assign(submissionRow, response.data);
        toast("Tests re-run");
        drawList();
      },
    });

    const feedbackInput = textarea({ value: submission.feedback || "", rows: 3, placeholder: "Write feedback" });
    const markInput = input({
      type: "number",
      step: "any",
      min: "0",
      max: String(maxMark),
      value: submission.mark != null ? String(submission.mark) : String(suggested),
      placeholder: `0 – ${maxMark}`,
    });
    markInput.classList.add("mark-input");

    const saveButton = button("Save feedback", {
      variant: "primary",
      onClick: async () => {
        const markText = markInput.value.trim();
        const markValue = markText === "" ? null : Number(markText);
        if (markValue != null && (!Number.isFinite(markValue) || markValue < 0 || markValue > maxMark)) {
          return toast(`Mark must be between 0 and ${maxMark}`, "warn");
        }
        saveButton.disabled = true;
        const response = await saveFeedback(submission.id, { mark: markValue, feedback: feedbackInput.value.trim() });
        saveButton.disabled = false;
        if (pageState.gone) return;
        if (!response.ok) return toast("Could not save feedback: " + response.error, "bad");
        const submissionRow = submissions.find((candidate) => candidate.id === submission.id);
        if (submissionRow) Object.assign(submissionRow, response.data);
        toast("Feedback saved");
        drawList();
      },
    });

    const questionId = questionIdOf(submission);
    const exerciseTitle = submission.exercise_title || exerciseTitles.get(questionId) || `Question #${questionId}`;
    const title = `${studentIdOf(submission)} · ${exerciseTitle} · attempt ${attemptOf(submission)}`;

    reviewHost.replaceChildren(
      card({ body: [
        h("div.detail-head",
          h("h2.detail-title", title),
          languageBadge(submission.language)),
        h("div.muted.small-note", "Submitted code (read-only)"),
        h("pre.console.snippet", { tabindex: "0", "aria-label": "Submitted code" }, submission.source_code || ""),
        submissionErrorSummary(submission, { showHidden: true }),
        h("div.test-results-box",
          h("div.section-head", runMeta, rerunButton),
          resultsHost),
        field("Feedback to student", feedbackInput),
        h("div.grade-row",
          field(`Mark (out of ${maxMark})`, h("div.row", markInput, h("span.muted.small-note", `Suggested from tests: ${suggested}`))),
          h("span.spacer"),
          saveButton),
      ] }));
  }

  async function loadSubmissions() {
    listHost.replaceChildren(loading("Loading submissions..."));
    const submissionFilter = {
      latest_only: attemptFilter.value === "latest",
      include_results: false,
    };
    if (exerciseFilter.value) submissionFilter.question_id = exerciseFilter.value;
    const submissionsResponse = await listSubmissions(submissionFilter);
    if (pageState.gone) return;
    if (!submissionsResponse.ok) {
      listHost.replaceChildren(errorBox("Could not load submissions: " + submissionsResponse.error, loadSubmissions));
      return;
    }
    submissions = submissionsResponse.data || [];
    drawList();
  }

  async function loadPage() {
    const questionsResponse = await listQuestions({ include_archived: true });
    if (pageState.gone) return;
    exerciseTitles = new Map((questionsResponse.data || []).map((question) => [question.id, question.title]));
    const requestedExerciseId = params.get("exercise") || "";
    exerciseFilter.replaceChildren(
      h("option", { value: "" }, "All exercises"),
      ...(questionsResponse.data || []).map((question) => h("option", { value: String(question.id) }, question.title)));
    exerciseFilter.value = requestedExerciseId;
    await loadSubmissions();
  }

  exerciseFilter.addEventListener("change", loadSubmissions);
  attemptFilter.addEventListener("change", loadSubmissions);
  loadPage();
}
