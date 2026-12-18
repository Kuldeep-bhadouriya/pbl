/* Interactive Chart.js rendering, count-up transitions, and live filter updates */

let trendChartInstance = null;
let sectorChartInstance = null;
let topItemsChartInstance = null;

const activeAnimations = new WeakMap();

if (typeof Chart !== "undefined") {
  Chart.defaults.font.family = '"Inter", system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
  Chart.defaults.color = "#64748b";
}

function formatNumber(num) {
  return Number(num || 0).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function animateNumericText(el, targetValue, formatter, duration = 550) {
  if (!el) return;
  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const target = Number(targetValue || 0);
  if (reducedMotion || Number.isNaN(target)) {
    el.textContent = formatter(target);
    return;
  }

  const prevFrame = activeAnimations.get(el);
  if (prevFrame) cancelAnimationFrame(prevFrame);

  const currentRaw = parseFloat(String(el.textContent).replace(/[^0-9.-]+/g, ""));
  const start = Number.isFinite(currentRaw) ? currentRaw : 0;
  const startTime = performance.now();

  function step(now) {
    const progress = Math.min((now - startTime) / duration, 1);
    const eased = 1 - Math.pow(1 - progress, 3);
    const current = start + (target - start) * eased;
    el.textContent = formatter(current);
    if (progress < 1) {
      activeAnimations.set(el, requestAnimationFrame(step));
    } else {
      el.textContent = formatter(target);
      activeAnimations.delete(el);
    }
  }

  activeAnimations.set(el, requestAnimationFrame(step));
}

function updateKpiCards(kpis) {
  const elRecords = document.getElementById("kpi-total-records");
  const elSupplied = document.getElementById("kpi-total-supplied");
  const elWastePct = document.getElementById("kpi-avg-waste-pct");
  const elCostLoss = document.getElementById("kpi-cost-loss");
  const elSavings = document.getElementById("kpi-potential-savings");
  const elPredictions = document.getElementById("kpi-total-predictions");

  animateNumericText(elRecords, kpis.total_records, (v) => Math.round(v).toLocaleString());
  if (elSupplied) {
    animateNumericText(elSupplied, kpis.total_supplied, (v) => `${formatNumber(v)} units supplied`);
  }
  animateNumericText(elWastePct, kpis.avg_wastage_pct, (v) => `${v.toFixed(2)}%`);
  animateNumericText(elCostLoss, kpis.total_cost_loss, (v) => formatNumber(v));
  if (elSavings) {
    animateNumericText(elSavings, kpis.estimated_potential_savings, (v) => `Est. savings: ${formatNumber(v)}`);
  }
  animateNumericText(elPredictions, kpis.total_predictions, (v) => Math.round(v).toLocaleString());
}

function createTooltipConfig() {
  return {
    backgroundColor: "rgba(33, 37, 41, 0.94)",
    titleColor: "#ffffff",
    bodyColor: "#e2e8f0",
    padding: 10,
    cornerRadius: 8,
    displayColors: true,
    boxPadding: 4,
  };
}

function renderTrendChart(trend) {
  const canvas = document.getElementById("trendChart");
  if (!canvas || typeof Chart === "undefined") return;

  const recent = trend.slice(-30);
  const labels = recent.map((d) => d.date);
  const supplied = recent.map((d) => d.supplied);
  const wasted = recent.map((d) => d.wasted);

  const ctx = canvas.getContext("2d");
  const suppliedGrad = ctx.createLinearGradient(0, 0, 0, 280);
  suppliedGrad.addColorStop(0, "rgba(13, 110, 253, 0.16)");
  suppliedGrad.addColorStop(1, "rgba(13, 110, 253, 0.0)");

  const wastedGrad = ctx.createLinearGradient(0, 0, 0, 280);
  wastedGrad.addColorStop(0, "rgba(220, 53, 69, 0.24)");
  wastedGrad.addColorStop(1, "rgba(220, 53, 69, 0.01)");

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
          backgroundColor: suppliedGrad,
          borderWidth: 2.5,
          pointRadius: 2.5,
          pointHoverRadius: 5,
          tension: 0.35,
          fill: true,
        },
        {
          label: "Wasted",
          data: wasted,
          borderColor: "#dc3545",
          backgroundColor: wastedGrad,
          borderWidth: 2.5,
          pointRadius: 2.5,
          pointHoverRadius: 5,
          tension: 0.35,
          fill: true,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },
      animation: { duration: 650, easing: "easeOutQuart" },
      plugins: {
        legend: { position: "top", labels: { usePointStyle: true, boxWidth: 8, padding: 14 } },
        tooltip: createTooltipConfig(),
      },
      scales: {
        x: { grid: { display: false } },
        y: {
          beginAtZero: true,
          grid: { color: "rgba(15, 23, 42, 0.05)" },
          border: { display: false },
        },
      },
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
          borderColor: "#ffffff",
          borderWidth: 2,
          hoverOffset: 8,
        },
      ],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      cutout: "66%",
      animation: { duration: 700, easing: "easeOutQuart" },
      plugins: {
        legend: { position: "bottom", labels: { usePointStyle: true, boxWidth: 8, padding: 12 } },
        tooltip: createTooltipConfig(),
      },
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
          backgroundColor: "rgba(220, 53, 69, 0.78)",
          hoverBackgroundColor: "#dc3545",
          borderColor: "#dc3545",
          borderWidth: 1,
          borderRadius: 6,
          barThickness: 22,
        },
      ],
    },
    options: {
      indexAxis: "y",
      responsive: true,
      maintainAspectRatio: false,
      animation: { duration: 650, easing: "easeOutQuart" },
      plugins: {
        legend: { display: false },
        tooltip: createTooltipConfig(),
      },
      scales: {
        x: {
          beginAtZero: true,
          grid: { color: "rgba(15, 23, 42, 0.05)" },
          border: { display: false },
        },
        y: {
          grid: { display: false },
        },
      },
    },
  });
}

function renderTopItemsTable(topItems) {
  const tbody = document.getElementById("top-items-tbody");
  if (!tbody) return;

  if (!topItems.length) {
    tbody.innerHTML = '<tr><td colspan="4" class="text-center text-muted py-3">No records match this filter.</td></tr>';
    return;
  }

  tbody.innerHTML = topItems
    .map(
      (item) => `
      <tr>
        <td class="fw-medium">${escapeHtml(item.item_name)}</td>
        <td><span class="soft-badge soft-badge-primary">${escapeHtml(item.sector)}</span></td>
        <td class="tabular-nums">${formatNumber(item.wasted)}</td>
        <td class="text-danger fw-semibold tabular-nums">${formatNumber(item.cost_loss)}</td>
      </tr>`
    )
    .join("");
}

function setDashboardLoading(isLoading) {
  const kpiRow = document.getElementById("kpi-row");
  if (kpiRow) kpiRow.classList.toggle("kpi-updating", isLoading);
  document.querySelectorAll(".chart-wrapper").forEach((el) => {
    el.style.opacity = isLoading ? "0.55" : "1";
  });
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

  setDashboardLoading(true);
  try {
    const resp = await fetch(`/api/summary?${params.toString()}`);
    if (!resp.ok) return;
    const data = await resp.json();

    updateKpiCards(data.kpis);
    renderTrendChart(data.trend);
    renderSectorChart(data.by_sector);
    renderTopItemsChart(data.top_items);
    renderTopItemsTable(data.top_items);
  } finally {
    setDashboardLoading(false);
  }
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
