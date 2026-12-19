// sales.js — sales page: filters, paged table, add-sale form, Excel export (owners).

import { apiFetch, downloadFile } from "./api.js";
import { startPage } from "./nav.js";
import { renderSaleForm } from "./sales-form.js";
import { buildFilterBar, readFilters, toQuery } from "./sales-filters.js";
import { renderPager, renderSalesTable } from "./sales-table.js";
import { el, reportError, showToast } from "./ui.js";

const view = { page: 1, pageSize: 20, user: null };

// Loads the current page of sales and draws the table and pager.
async function loadSales() {
  try {
    const query = toQuery(readFilters(), { page: view.page, page_size: view.pageSize });
    const data = await apiFetch("/api/sales?" + query);
    renderSalesTable(document.getElementById("sales-table"), data.items, view.user.role === "owner", deleteRow);
    renderPager(document.getElementById("pager"), data, goToPage, changePageSize);
  } catch (error) {
    reportError(error);
  }
}

// Shows another page.
function goToPage(page) {
  view.page = page;
  loadSales();
}

// Changes rows per page and returns to page 1.
function changePageSize(size) {
  view.pageSize = size;
  goToPage(1);
}

// Deletes a sale line after a confirmation (owners only; the server checks too).
async function deleteRow(row) {
  if (!window.confirm(`Delete this ${row.product} row for ${row.customer}?`)) return;
  try {
    await apiFetch(`/api/sales/${row.sale_item_id}`, { method: "DELETE" });
    showToast("Row deleted.", "success");
    await loadSales();
  } catch (error) {
    reportError(error);
  }
}

// Downloads the filtered rows (all pages) as an Excel file.
async function exportExcel() {
  try {
    await downloadFile("/api/export/excel?" + toQuery(readFilters()), "sales_export.xlsx");
  } catch (error) {
    reportError(error);
  }
}

// Builds the toolbar; only owners get the Excel button.
function buildToolbar(host) {
  if (view.user.role !== "owner") return;
  const button = el("button", "btn btn-outline", "Download Excel");
  button.type = "button";
  button.addEventListener("click", exportExcel);
  const bar = el("div", "toolbar");
  bar.appendChild(button);
  host.parentElement.prepend(bar);
}

// Starts the page: guard, filter bar, form, first load.
async function init() {
  view.user = await startPage("sales", ["owner", "staff"]);
  try {
    const [categories, customers, products] = await Promise.all(
      ["/api/categories", "/api/customers", "/api/products"].map((path) => apiFetch(path)));
    document.getElementById("filter-card").appendChild(buildFilterBar(categories, () => goToPage(1)));
    renderSaleForm(document.getElementById("form-card"), customers, products, loadSales);
    buildToolbar(document.getElementById("sales-table"));
    await loadSales();
  } catch (error) {
    reportError(error);
  }
}

init();
