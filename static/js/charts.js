/* Interactive Chart.js rendering and live filter updates for the dashboard */

let trendChartInstance = null;
let sectorChartInstance = null;
let topItemsChartInstance = null;

function formatNumber(num) {
  return Number(num || 0).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function updateKpiCards(kpis) {
  const elRecords = document.getElementById("kpi-total-records");
  const elSupplied = document.getElementById("kpi-total-supplied");
  const elWastePct = document.getElementById("kpi-avg-waste-pct");
  const elCostLoss = document.getElementById("kpi-cost-loss");
  const elSavings = document.getElementById("kpi-potential-savings");
  const elPredictions = document.getElementById("kpi-total-predictions");

  if (elRecords) elRecords.textContent = kpis.total_records;
  if (elSupplied) elSupplied.textContent = `${formatNumber(kpis.total_supplied)} units supplied`;
  if (elWastePct) elWastePct.textContent = `${kpis.avg_wastage_pct}%`;
  if (elCostLoss) elCostLoss.textContent = formatNumber(kpis.total_cost_loss);
  if (elSavings) elSavings.textContent = `Est. savings: ${formatNumber(kpis.estimated_potential_savings)}`;
  if (elPredictions) elPredictions.textContent = kpis.total_predictions;
}

function renderTrendChart(trend) {
  const canvas = document.getElementById("trendChart");
  if (!canvas || typeof Chart === "undefined") return;

  const recent = trend.slice(-30);
  const labels = recent.map((d) => d.date);
  const supplied = recent.map((d) => d.supplied);
  const wasted = recent.map((d) => d.wasted);

  if (trendChartInstance) trendChartInstance.destroy();
  trendChartInstance = new Chart(canvas, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Supplied",
          data: supplied,
          borderColor: "#0d6efd",
          backgroundColor: "rgba(13, 110, 253, 0.1)",
          tension: 0.3,
          fill: false,
        },
        {
          label: "Wasted",
          data: wasted,
          borderColor: "#dc3545",
          backgroundColor: "rgba(220, 53, 69, 0.15)",
          tension: 0.3,
          fill: true,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: "top" } },
      scales: { y: { beginAtZero: true } },
    },
  });
}

function renderSectorChart(bySector) {
  const canvas = document.getElementById("sectorChart");
  if (!canvas || typeof Chart === "undefined") return;

  const labels = bySector.map((s) => `${s.sector} (${s.wastage_pct}%)`);
  const losses = bySector.map((s) => s.cost_loss);
  const colors = ["#198754", "#0d6efd", "#ffc107", "#dc3545", "#6f42c1"];

  if (sectorChartInstance) sectorChartInstance.destroy();
  sectorChartInstance = new Chart(canvas, {
    type: "doughnut",
    data: {
      labels,
      datasets: [
        {
          data: losses,
          backgroundColor: colors.slice(0, labels.length),
          borderWidth: 1,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { position: "bottom" } },
    },
  });
}

function renderTopItemsChart(topItems) {
  const canvas = document.getElementById("topItemsChart");
  if (!canvas || typeof Chart === "undefined") return;

  const labels = topItems.map((i) => i.item_name);
  const losses = topItems.map((i) => i.cost_loss);

  if (topItemsChartInstance) topItemsChartInstance.destroy();
  topItemsChartInstance = new Chart(canvas, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Cost Loss",
          data: losses,
          backgroundColor: "rgba(220, 53, 69, 0.75)",
          borderColor: "#dc3545",
          borderWidth: 1,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: { x: { beginAtZero: true } },
    },
  });
}

function renderTopItemsTable(topItems) {
  const tbody = document.getElementById("top-items-tbody");
  if (!tbody) return;

  if (!topItems.length) {
    tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted">No records match this filter.</td></tr>';
    return;
  }

  tbody.innerHTML = topItems
    .map(
      (item) => `
      <tr>
        <td class="fw-medium">${item.item_name}</td>
        <td><span class="badge bg-light text-dark border">${item.sector}</span></td>
        <td>${formatNumber(item.wasted)}</td>
        <td class="text-danger fw-semibold">${formatNumber(item.cost_loss)}</td>
      </tr>`
    )
    .join("");
}

async function loadDashboardData() {
  const sectorEl = document.getElementById("filter-sector");
  const daysEl = document.getElementById("filter-days");
  if (!sectorEl || !daysEl) return;

  const params = new URLSearchParams();
  if (sectorEl.value && sectorEl.value !== "All") {
    params.set("sector", sectorEl.value);
  }
  if (daysEl.value) {
    params.set("days", daysEl.value);
  }

  const resp = await fetch(`/api/summary?${params.toString()}`);
  if (!resp.ok) return;
  const data = await resp.json();

  updateKpiCards(data.kpis);
  renderTrendChart(data.trend);
  renderSectorChart(data.by_sector);
  renderTopItemsChart(data.top_items);
  renderTopItemsTable(data.top_items);
}

document.addEventListener("DOMContentLoaded", () => {
  if (window.INITIAL_SUMMARY) {
    updateKpiCards(window.INITIAL_SUMMARY.kpis);
    renderTrendChart(window.INITIAL_SUMMARY.trend);
    renderSectorChart(window.INITIAL_SUMMARY.by_sector);
    renderTopItemsChart(window.INITIAL_SUMMARY.top_items);
    renderTopItemsTable(window.INITIAL_SUMMARY.top_items);
  }

  const sectorEl = document.getElementById("filter-sector");
  const daysEl = document.getElementById("filter-days");
  if (sectorEl) sectorEl.addEventListener("change", loadDashboardData);
  if (daysEl) daysEl.addEventListener("change", loadDashboardData);
});
