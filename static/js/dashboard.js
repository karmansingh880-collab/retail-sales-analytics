// dashboard.js — owner-only page: KPI cards, monthly revenue chart, top products.

import { apiFetch } from "./api.js";
import { drawMonthlyChart, drawTopProductsChart } from "./dashboard-charts.js";
import { startPage } from "./nav.js";
import { buildFilterBar, readFilters, toQuery } from "./sales-filters.js";
import { el, money, reportError } from "./ui.js";

// Builds one KPI card.
function kpiCard(label, value) {
  const card = el("div", "kpi");
  card.append(el("div", "kpi-label", label), el("div", "kpi-value", value));
  return card;
}

// Draws the four KPI cards from /api/stats.
function renderKpis(stats) {
  document.getElementById("kpis").replaceChildren(
    kpiCard("Total revenue", money(stats.total_revenue)),
    kpiCard("Orders", String(stats.total_orders)),
    kpiCard("Units sold", String(stats.total_units)),
    kpiCard("Average order value", money(stats.avg_order_value)),
  );
}

// Says whether the numbers are for everything or for the chosen filters.
function describeFilters(filters) {
  const active = Object.values(filters).some((value) => value !== "");
  document.getElementById("filter-note").textContent = active
    ? "Showing numbers for the filtered sales only."
    : "Showing numbers for all sales.";
}

// Loads all report data in parallel, with the same filters as the sales page, and draws it.
async function loadDashboard() {
  const filters = readFilters();
  describeFilters(filters);
  const query = toQuery(filters);
  const top = toQuery(filters, { limit: 5 });
  try {
    const [stats, monthly, topProducts] = await Promise.all([
      apiFetch("/api/stats?" + query),
      apiFetch("/api/charts/monthly-revenue?" + query),
      apiFetch("/api/charts/top-products?" + top),
    ]);
    renderKpis(stats);
    drawMonthlyChart(monthly);
    drawTopProductsChart(topProducts);
  } catch (error) {
    reportError(error);
  }
}

// Starts the page for owners only: filter bar first, then the numbers.
async function init() {
  await startPage("dashboard", ["owner"]);
  try {
    const categories = await apiFetch("/api/categories");
    document.getElementById("filter-card").appendChild(buildFilterBar(categories, loadDashboard));
  } catch (error) {
    reportError(error);
  }
  await loadDashboard();
}

init();
