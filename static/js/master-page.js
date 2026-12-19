// master-page.js — shared list + add form + delete for Products and Customers.
// Staff see the list only; owners also get the add form and Delete buttons.

import { apiFetch } from "./api.js";
import { startPage } from "./nav.js";
import { el, field, input, reportError, showToast } from "./ui.js";

// Builds the add form from the config's field list; returns it with a read() function.
function buildForm(config, onSubmit) {
  const inputs = config.fields.map((f) => input(f.type, { placeholder: f.label, step: f.step || "", required: true }));
  const row = el("div", "row");
  config.fields.forEach((f, i) => row.appendChild(field(f.label, inputs[i])));
  const button = el("button", "btn", config.addLabel);
  button.type = "button";
  button.addEventListener("click", () => onSubmit(Object.fromEntries(config.fields.map((f, i) => [f.name, inputs[i].value]))));
  row.appendChild(button);
  return row;
}

// Builds one table row, with a Delete button for owners.
function buildRow(config, item, canEdit, onDelete) {
  const tr = el("tr");
  for (const column of config.columns) tr.appendChild(el("td", column.className || "", column.format(item)));
  if (canEdit) {
    const cell = el("td");
    const button = el("button", "btn btn-danger", "Delete");
    button.type = "button";
    button.addEventListener("click", () => onDelete(item));
    cell.appendChild(button);
    tr.appendChild(cell);
  }
  return tr;
}

// Draws the table of items.
function renderTable(config, items, canEdit, onDelete) {
  const head = el("tr");
  [...config.columns.map((c) => c.title), ...(canEdit ? [""] : [])].forEach((t) => head.appendChild(el("th", "", t)));
  const thead = el("thead");
  thead.appendChild(head);
  const body = el("tbody");
  body.append(...items.map((item) => buildRow(config, item, canEdit, onDelete)));
  const table = el("table");
  table.append(thead, body);
  document.getElementById("table-host").replaceChildren(items.length ? table : el("div", "empty", config.empty));
}

// Creates the load / add / delete actions for one page.
function createActions(config, canEdit) {
  // Reloads the list from the API.
  async function load() {
    try {
      renderTable(config, await apiFetch(config.listPath), canEdit, remove);
    } catch (error) {
      reportError(error);
    }
  }
  // Sends the add form to the API (numbers are sent as numbers).
  async function add(values) {
    try {
      await apiFetch(config.listPath, { method: "POST", body: JSON.stringify(config.toBody(values)) });
      showToast(config.addedMessage, "success");
      await load();
    } catch (error) {
      reportError(error);
    }
  }
  // Deletes one item after a confirmation.
  async function remove(item) {
    if (!window.confirm(config.confirmText(item))) return;
    try {
      await apiFetch(`${config.listPath}/${item[config.idKey]}`, { method: "DELETE" });
      showToast(config.deletedMessage, "success");
      await load();
    } catch (error) {
      reportError(error);
    }
  }
  return { load, add };
}

// Starts a master-data page described by `config`.
export async function startMasterPage(config) {
  const user = await startPage(config.page, ["owner", "staff"]);
  const canEdit = user.role === "owner";
  const { load, add } = createActions(config, canEdit);
  if (canEdit) {
    const card = document.getElementById("form-card");
    card.classList.remove("hidden");
    card.replaceChildren(el("h2", "", config.addLabel), buildForm(config, add));
  }
  await load();
}
