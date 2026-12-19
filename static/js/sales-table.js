// sales-table.js — the sales table and the pager under it.

import { el, money } from "./ui.js";

const COLUMNS = ["Date", "Customer", "Product", "Category", "Qty", "Unit price", "Discount", "Revenue", "Payment"];
const NUMERIC = new Set(["Qty", "Unit price", "Discount", "Revenue"]);

// Builds the delete button cell (owners only).
function deleteCell(row, onDelete) {
  const cell = el("td");
  const button = el("button", "btn btn-danger", "Delete");
  button.type = "button";
  button.addEventListener("click", () => onDelete(row));
  cell.appendChild(button);
  return cell;
}

// Builds one table row.
function buildRow(row, canDelete, onDelete) {
  const tr = el("tr");
  const values = [row.sale_date, row.customer, row.product, row.category, String(row.quantity),
    money(row.unit_price), `${Math.round(row.discount_rate * 1000) / 10}%`, money(row.revenue), row.payment_method];
  values.forEach((value, index) => tr.appendChild(el("td", NUMERIC.has(COLUMNS[index]) ? "num" : "", value)));
  if (canDelete) tr.appendChild(deleteCell(row, onDelete));
  return tr;
}

// Draws the table, or a message when nothing matches the filters.
export function renderSalesTable(host, items, canDelete, onDelete) {
  if (items.length === 0) {
    host.replaceChildren(el("div", "empty", "No sales match these filters."));
    return;
  }
  const head = el("tr");
  const titles = canDelete ? [...COLUMNS, ""] : COLUMNS;
  titles.forEach((title) => head.appendChild(el("th", NUMERIC.has(title) ? "num" : "", title)));
  const body = el("tbody");
  body.append(...items.map((row) => buildRow(row, canDelete, onDelete)));
  const thead = el("thead");
  thead.appendChild(head);
  const table = el("table");
  table.append(thead, body);
  host.replaceChildren(table);
}

// Builds a Previous / Next button.
function pagerButton(label, disabled, onClick) {
  const button = el("button", "btn btn-outline", label);
  button.type = "button";
  button.disabled = disabled;
  button.addEventListener("click", onClick);
  return button;
}

// Builds the page-size dropdown.
function pageSizeSelect(current, onChange) {
  const select = el("select");
  for (const size of [10, 20, 50]) select.appendChild(new Option(`${size} per page`, size, false, size === current));
  select.addEventListener("change", () => onChange(Number(select.value)));
  return select;
}

// Draws "Showing a-b of total" with Previous/Next and the page-size choice.
export function renderPager(host, data, onPage, onPageSize) {
  const first = data.total === 0 ? 0 : (data.page - 1) * data.page_size + 1;
  const last = Math.min(data.page * data.page_size, data.total);
  const buttons = el("div", "pager-buttons");
  buttons.append(
    pagerButton("Previous", data.page <= 1, () => onPage(data.page - 1)),
    el("span", "", `Page ${data.page} of ${Math.max(data.pages, 1)}`),
    pagerButton("Next", data.page >= data.pages, () => onPage(data.page + 1)),
    pageSizeSelect(data.page_size, onPageSize),
  );
  host.replaceChildren(el("span", "muted", `Showing ${first}-${last} of ${data.total}`), buttons);
}
