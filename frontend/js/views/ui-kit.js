// UI kit page (#/ui-kit). All the shared components on one page, for the groups building pages.
// The data is fake, it's only there so you can see what things look like.
import { h } from "../dom.js";
import { STATUS_INFO } from "../status.js";
import { createCodePanel } from "../code-panel.js";
import {
  badge, button, card, confirmDialog, emptyState, errorBox, field, formatMs, input, loading,
  pageHeader, select, statusBadge, table, textarea, toast,
} from "../ui.js";

const sampleSubmissions = [
  { student: "Student A", exercise: "Sum of two numbers", language: "Java", status: "success", time: 412, score: "3/3" },
  { student: "Student B", exercise: "Sum of two numbers", language: "Python", status: "runtime_error", time: 95, score: "1/3" },
  { student: "Student C", exercise: "Factorial", language: "C", status: "compile_error", time: 230, score: "0/3" },
  { student: "Student D", exercise: "Factorial", language: "Haskell", status: "timeout", time: 5000, score: "0/3" },
];

function code(text) {
  return h("pre.console.snippet", text.trim());
}

export function renderUiKit(container) {
  container.append(pageHeader("UI kit", {
    subtitle: "Shared components from frontend/js/ui.js and code-panel.js. Example data only.",
    actions: [button("Back to playground", { variant: "ghost", onClick: () => { location.hash = "#/playground"; } })],
  }));

  const grid = h("div.kit-grid");
  container.append(grid);

  // Buttons and badges
  grid.append(card({
    title: "Buttons and badges",
    body: [
      h("div.row", button("Primary", { variant: "primary" }), button("Normal"), button("Ghost", { variant: "ghost" }),
        button("Delete", { variant: "danger" }), button("Disabled", { disabled: true })),
      h("div.row", Object.keys(STATUS_INFO).map((s) => statusBadge(s))),
      h("div.row", badge("Group 4"), badge("3/3", "ok"), badge("Late", "warn")),
      code(`button("Save", { variant: "primary", onClick: save })
statusBadge(result.status)   // e.g. "runtime_error"
badge("3/3", "ok")`),
    ],
  }));

  // Form
  const title = input({ placeholder: "e.g. Sum of two numbers" });
  const lang = select([{ value: "java", label: "Java" }, { value: "python", label: "Python" }, { value: "c", label: "C" }], "java");
  const desc = textarea({ placeholder: "What should the program do?" });
  grid.append(card({
    title: "Form fields",
    body: [
      h("form.form", { onsubmit: (e) => { e.preventDefault(); toast(`Saved "${title.value || "untitled"}" (demo only)`); } },
        field("Exercise title", title),
        field("Language", lang, "Students must answer in this language."),
        field("Description", desc),
        h("div.row", button("Save exercise", { variant: "primary", type: "submit" }))),
      code(`field("Exercise title", input({ placeholder: "..." }))
field("Language", select(["java", "python"], "java"), "hint text")`),
    ],
  }));

  // Table
  grid.append(card({
    title: "Table",
    className: "wide",
    body: [
      table({
        columns: [
          { key: "student", label: "Student" },
          { key: "exercise", label: "Exercise" },
          { key: "language", label: "Language" },
          { key: "status", label: "Result", render: (r) => statusBadge(r.status) },
          { key: "time", label: "Time", align: "right", render: (r) => formatMs(r.time) },
          { key: "score", label: "Tests", align: "right" },
        ],
        rows: sampleSubmissions,
      }),
      code(`table({
  columns: [
    { key: "student", label: "Student" },
    { key: "status", label: "Result", render: (row) => statusBadge(row.status) },
  ],
  rows: submissions,
  empty: "No submissions yet.",
})`),
    ],
  }));

  // States
  grid.append(card({
    title: "Loading, empty and error states",
    body: [
      loading("Loading submissions..."),
      emptyState("No exercises yet.", "Lecturers can add one from the Lecturer page."),
      errorBox("Could not load the exercise list (HTTP 500).", () => toast("Retry clicked", "muted")),
    ],
  }));

  // Feedback
  grid.append(card({
    title: "Messages and dialogs",
    body: [
      h("div.row",
        button("Show success", { onClick: () => toast("Submission saved") }),
        button("Show error", { onClick: () => toast("Could not reach the server", "bad") }),
        button("Ask to confirm", {
          variant: "danger",
          onClick: async () => {
            const yes = await confirmDialog({ title: "Delete exercise?", text: "This can't be undone.", confirmLabel: "Delete", danger: true });
            toast(yes ? "Deleted (demo only)" : "Cancelled", yes ? "ok" : "muted");
          },
        })),
      code(`toast("Saved");                       // tones: ok, warn, bad, muted
if (await confirmDialog({ title: "Delete?", danger: true })) { ... }`),
    ],
  }));

  // Code panel
  const panelHost = h("div");
  grid.append(card({
    title: "Code panel (for exercise and submission pages)",
    className: "wide",
    body: [
      panelHost,
      code(`const panel = createCodePanel(host, {
  language: "java",
  code: exercise.starter_code,
  submitLabel: "Submit solution",
  onSubmit: async (code, language) => api.post("/submissions", { exercise_id, language, source_code: code }),
});`),
    ],
  }));
  createCodePanel(panelHost, {
    language: "java",
    code: `public class Main {
    public static void main(String[] args) {
        System.out.println("Hello from the code panel");
    }
}
`,
    submitLabel: "Submit (demo)",
    onSubmit: async () => toast("This is where the page would send the solution to Group 6's API", "muted"),
  });
}
