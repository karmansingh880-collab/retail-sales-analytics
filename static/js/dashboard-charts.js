// dashboard-charts.js — Chart.js drawings for the dashboard (Chart is loaded from the CDN).

const BLUE = "#2f6fed";
const charts = {};

// Draws or redraws a chart on a canvas, destroying the old one first.
function draw(canvasId, config) {
  if (charts[canvasId]) charts[canvasId].destroy();
  charts[canvasId] = new Chart(document.getElementById(canvasId), config);
}

// Formats an axis tick as thousands (e.g. 20k).
function thousands(value) {
  return value >= 1000 ? `${value / 1000}k` : value;
}

// Line chart of revenue per month.
export function drawMonthlyChart(data) {
  draw("monthly-chart", {
    type: "line",
    data: { labels: data.labels, datasets: [{ label: "Revenue", data: data.values, borderColor: BLUE,
      backgroundColor: "rgba(47,111,237,0.15)", fill: true, tension: 0.3 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } },
      scales: { y: { beginAtZero: true, ticks: { callback: thousands } } } },
  });
}

// Horizontal bar chart of the best-selling products.
export function drawTopProductsChart(data) {
  draw("top-chart", {
    type: "bar",
    data: { labels: data.labels, datasets: [{ label: "Revenue", data: data.values, backgroundColor: BLUE }] },
    options: { indexAxis: "y", responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { callback: thousands } } } },
  });
}
