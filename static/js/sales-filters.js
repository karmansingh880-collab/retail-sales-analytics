// sales-filters.js — the filter bar: text, date range and category checkboxes.

import { el, field, input } from "./ui.js";

// Builds the row of category checkboxes.
function buildCategoryBox(categories) {
  const box = el("div", "category-box");
  for (const name of categories) {
    const label = el("label");
    const box1 = input("checkbox", { value: name });
    label.append(box1, document.createTextNode(name));
    box.appendChild(label);
  }
  return box;
}

// Builds the filter bar; onChange runs when the user presses Apply or Clear.
export function buildFilterBar(categories, onChange) {
  const text = input("search", { placeholder: "Customer or product", id: "f-q" });
  const from = input("date", { id: "f-from" });
  const to = input("date", { id: "f-to" });
  const categoryBox = buildCategoryBox(categories);
  const apply = el("button", "btn", "Apply");
  const clear = el("button", "btn btn-outline", "Clear");
  apply.type = clear.type = "button";
  const row = el("div", "row filter-bar");
  row.append(field("Search", text), field("From", from), field("To", to), apply, clear);
  const wrap = el("div");
  wrap.append(row, el("div", "muted", "Categories (none ticked = all)"), categoryBox);
  apply.addEventListener("click", onChange);
  text.addEventListener("keydown", (event) => event.key === "Enter" && onChange());
  clear.addEventListener("click", () => {
    text.value = from.value = to.value = "";
    categoryBox.querySelectorAll("input").forEach((box) => (box.checked = false));
    onChange();
  });
  return wrap;
}

// Reads the current filter values into the query-string fields the API expects.
export function readFilters() {
  const ticked = [...document.querySelectorAll(".category-box input:checked")].map((box) => box.value);
  return {
    q: document.getElementById("f-q").value.trim(),
    date_from: document.getElementById("f-from").value,
    date_to: document.getElementById("f-to").value,
    category: ticked.join(","),
  };
}

// Turns filters (and optional paging) into a query string, leaving out empty values.
export function toQuery(filters, extra = {}) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries({ ...filters, ...extra })) {
    if (value !== "" && value !== undefined) params.set(key, value);
  }
  return params.toString();
}
