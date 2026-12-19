// dashboard.js — owner-only page: KPI cards, monthly revenue chart, top products.

import { apiFetch } from "./api.js";
import { drawMonthlyChart, drawTopProductsChart } from "./dashboard-charts.js";
import { startPage } from "./nav.js";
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

// Loads all report data in parallel and draws it.
async function loadDashboard() {
  try {
    const [stats, monthly, top] = await Promise.all([
      apiFetch("/api/stats"),
      apiFetch("/api/charts/monthly-revenue"),
      apiFetch("/api/charts/top-products?limit=5"),
    ]);
    renderKpis(stats);
    drawMonthlyChart(monthly);
    drawTopProductsChart(top);
  } catch (error) {
    reportError(error);
  }
}

// Starts the page for owners only.
async function init() {
  await startPage("dashboard", ["owner"]);
  await loadDashboard();
}

init();
