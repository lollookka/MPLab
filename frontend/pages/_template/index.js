// Starter page for Groups 4, 5, 6 and 9. Copy the folder (e.g. to pages/exercises/), change the
// endpoint and columns, then set `enabled: true` for your page in js/pages.js.
//
// Flow: show a spinner, fetch from the API, then show either the table, an empty message,
// or an error box with a retry button.
import { h } from "../../js/dom.js";
import { api } from "../../js/api.js";
import { navigate } from "../../js/router.js";
import { button, emptyState, errorBox, loading, pageHeader, table } from "../../js/ui.js";

export default {
  // The menu label comes from js/pages.js, not from here.
  render(container, params) {
    // params holds the query string, e.g. #/exercises?id=3 -> params.get("id") === "3"
    const body = h("div");
    container.append(
      pageHeader("My page", {
        subtitle: "Replace this with a short description of the page.",
        actions: [button("Reload", { variant: "ghost", onClick: () => load() })],
      }),
      body);

    let gone = false;

    async function load() {
      body.replaceChildren(loading());
      const res = await api.get("/questions"); // your group's endpoint
      if (gone) return; // the user already left the page

      if (!res.ok) {
        body.replaceChildren(errorBox(res.error, load));
        return;
      }
      const rows = Array.isArray(res.data) ? res.data : res.data.items || [];
      body.replaceChildren(rows.length === 0
        ? emptyState("Nothing here yet.")
        : table({
            columns: [
              { key: "id", label: "#" },
              { key: "title", label: "Title" },
              { key: "language", label: "Language" },
              { key: "open", label: "", render: (r) => button("Open", { onClick: () => navigate("exercises", { id: r.id }) }) },
            ],
            rows,
          }));
    }

    load();

    // Called when the user goes to another page.
    return () => { gone = true; };
  },
};
