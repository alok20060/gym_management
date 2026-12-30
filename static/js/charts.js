/* =====================================================================
   PulseFit Smart Gym — Chart.js Dark Neumorphism Theme
   ===================================================================== */

(function () {
  const ACCENT = "#A3FF5C";
  const ACCENT_DARK = "#79D936";
  const SUCCESS = "#4ADE80";
  const WARNING = "#FACC15";
  const DANGER = "#FB7185";
  const INFO = "#60A5FA";
  const MUTED = "#556070";

  const SURFACE = "#292F39";
  const GRID = "rgba(255, 255, 255, 0.05)";
  const TEXT = "#929BAA";
  const TOOLTIP_BORDER = "rgba(163, 255, 92, 0.25)";

  if (typeof Chart !== "undefined") {
    Chart.defaults.color = TEXT;
    Chart.defaults.font.family = "'Inter', sans-serif";
    Chart.defaults.plugins.legend.labels.boxWidth = 10;
    Chart.defaults.plugins.legend.labels.usePointStyle = true;
  }

  function makeGradient(ctx, colorTop, colorBottom) {
    const gradient = ctx.createLinearGradient(0, 0, 0, 270);
    gradient.addColorStop(0, colorTop);
    gradient.addColorStop(1, colorBottom);
    return gradient;
  }

  function baseTooltip(extraCallbacks) {
    return {
      backgroundColor: "#20242B",
      titleColor: "#F1F4F8",
      bodyColor: "#C5CEDB",
      borderColor: TOOLTIP_BORDER,
      borderWidth: 1,
      padding: 10,
      cornerRadius: 10,
      displayColors: true,
      callbacks: extraCallbacks || {},
    };
  }

  function baseScaleOptions(yPrefix) {
    return {
      x: {
        grid: { display: false },
        border: { display: false },
        ticks: { color: TEXT },
      },
      y: {
        beginAtZero: true,
        grid: { color: GRID },
        border: { display: false },
        ticks: {
          color: TEXT,
          callback: (val) => (yPrefix ? `${yPrefix}${val}` : val),
        },
      },
    };
  }

  function renderRevenueChart(canvasId, labels, values, currency) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined") return null;
    const ctx = el.getContext("2d");
    const grad = makeGradient(ctx, "rgba(163, 255, 92, 0.26)", "rgba(163, 255, 92, 0.0)");
    return new Chart(ctx, {
      type: "line",
      data: {
        labels: labels || [],
        datasets: [
          {
            label: "Revenue",
            data: values || [],
            borderColor: ACCENT,
            backgroundColor: grad,
            borderWidth: 2.6,
            tension: 0.38,
            fill: true,
            pointRadius: 4,
            pointHoverRadius: 6,
            pointBackgroundColor: SURFACE,
            pointBorderColor: ACCENT,
            pointBorderWidth: 2.5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: baseTooltip({
            label: (item) => ` ${currency || "$"}${Number(item.raw || 0).toFixed(2)}`,
          }),
        },
        scales: baseScaleOptions(currency || "$"),
      },
    });
  }

  function renderAttendanceChart(canvasId, labels, values) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined") return null;
    return new Chart(el, {
      type: "bar",
      data: {
        labels: labels || [],
        datasets: [
          {
            label: "Visits",
            data: values || [],
            backgroundColor: ACCENT_DARK,
            hoverBackgroundColor: ACCENT,
            borderRadius: 8,
            borderSkipped: false,
            maxBarThickness: 34,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: baseTooltip(),
        },
        scales: baseScaleOptions(""),
      },
    });
  }

  function renderStatusChart(canvasId, statusObj) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined") return null;
    const s = statusObj || { Active: 0, Expired: 0, Cancelled: 0 };
    return new Chart(el, {
      type: "doughnut",
      data: {
        labels: ["Active", "Expired", "Cancelled"],
        datasets: [
          {
            data: [s.Active || 0, s.Expired || 0, s.Cancelled || 0],
            backgroundColor: [ACCENT, DANGER, MUTED],
            borderColor: SURFACE,
            borderWidth: 4,
            hoverOffset: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "68%",
        plugins: {
          legend: { position: "bottom", labels: { color: "#C5CEDB", padding: 16 } },
          tooltip: baseTooltip(),
        },
      },
    });
  }

  function renderPlanDistributionChart(canvasId, distObj) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined") return null;
    const labels = distObj?.labels || [];
    const counts = distObj?.counts || [];
    return new Chart(el, {
      type: "doughnut",
      data: {
        labels,
        datasets: [
          {
            data: counts,
            backgroundColor: [INFO, WARNING, SUCCESS, ACCENT],
            borderColor: SURFACE,
            borderWidth: 4,
            hoverOffset: 6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: "64%",
        plugins: {
          legend: { position: "bottom", labels: { color: "#C5CEDB", padding: 14 } },
          tooltip: baseTooltip(),
        },
      },
    });
  }

  function renderRegistrationsChart(canvasId, labels, values) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined") return null;
    const ctx = el.getContext("2d");
    const grad = makeGradient(ctx, "rgba(96, 165, 250, 0.24)", "rgba(96, 165, 250, 0.0)");
    return new Chart(ctx, {
      type: "line",
      data: {
        labels: labels || [],
        datasets: [
          {
            label: "New Members",
            data: values || [],
            borderColor: INFO,
            backgroundColor: grad,
            borderWidth: 2.5,
            tension: 0.38,
            fill: true,
            pointRadius: 4,
            pointBackgroundColor: SURFACE,
            pointBorderColor: INFO,
            pointBorderWidth: 2.5,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: baseTooltip(),
        },
        scales: baseScaleOptions(""),
      },
    });
  }

  let reportFitnessInstance = null;

  function renderFitnessDualChart(canvasId, fitnessData) {
    const el = document.getElementById(canvasId);
    if (!el || typeof Chart === "undefined") return null;
    if (reportFitnessInstance) {
      reportFitnessInstance.destroy();
      reportFitnessInstance = null;
    }
    reportFitnessInstance = new Chart(el, {
      type: "line",
      data: {
        labels: fitnessData?.labels || [],
        datasets: [
          {
            label: "Weight (kg)",
            data: fitnessData?.weights || [],
            borderColor: ACCENT,
            backgroundColor: "rgba(163, 255, 92, 0.14)",
            borderWidth: 2.6,
            tension: 0.34,
            yAxisID: "y",
            pointRadius: 4,
            pointBackgroundColor: SURFACE,
          },
          {
            label: "BMI",
            data: fitnessData?.bmis || [],
            borderColor: WARNING,
            backgroundColor: "rgba(250, 204, 21, 0.12)",
            borderWidth: 2.2,
            borderDash: [5, 4],
            tension: 0.34,
            yAxisID: "y1",
            pointRadius: 4,
            pointBackgroundColor: SURFACE,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        plugins: {
          legend: { position: "top", labels: { color: "#C5CEDB" } },
          tooltip: baseTooltip(),
        },
        scales: {
          x: { grid: { display: false }, border: { display: false }, ticks: { color: TEXT } },
          y: {
            type: "linear",
            position: "left",
            grid: { color: GRID },
            border: { display: false },
            ticks: { color: ACCENT, callback: (v) => `${v} kg` },
          },
          y1: {
            type: "linear",
            position: "right",
            grid: { drawOnChartArea: false },
            border: { display: false },
            ticks: { color: WARNING },
          },
        },
      },
    });
    return reportFitnessInstance;
  }

  // Public Initializers
  window.initDashboardCharts = function (data) {
    if (!data || !data.labels) return;
    renderRevenueChart("dashRevenueChart", data.labels, data.revenue, data.currency);
    renderAttendanceChart("dashAttendanceChart", data.labels, data.attendance);
    renderPlanDistributionChart("dashDistributionChart", data.plan_distribution);
    renderRegistrationsChart("dashGrowthChart", data.labels, data.registrations);
    renderStatusChart("dashStatusChart", data.membership_status);
  };

  window.initFitnessCharts = function (data) {
    if (!data || typeof Chart === "undefined") return;
    const wEl = document.getElementById("fitnessWeightChart");
    if (wEl) {
      const ctx = wEl.getContext("2d");
      const grad = makeGradient(ctx, "rgba(163, 255, 92, 0.25)", "rgba(163, 255, 92, 0.0)");
      new Chart(ctx, {
        type: "line",
        data: {
          labels: data.labels || [],
          datasets: [
            {
              label: "Weight (kg)",
              data: data.weights || [],
              borderColor: ACCENT,
              backgroundColor: grad,
              fill: true,
              tension: 0.35,
              borderWidth: 2.6,
              pointRadius: 5,
              pointBackgroundColor: SURFACE,
              pointBorderColor: ACCENT,
              pointBorderWidth: 2.5,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false }, tooltip: baseTooltip() },
          scales: {
            x: { grid: { display: false }, border: { display: false }, ticks: { color: TEXT } },
            y: { grid: { color: GRID }, border: { display: false }, ticks: { color: TEXT, callback: (v) => `${v} kg` } },
          },
        },
      });
    }

    const bEl = document.getElementById("fitnessBmiChart");
    if (bEl) {
      const ctx = bEl.getContext("2d");
      const grad = makeGradient(ctx, "rgba(250, 204, 21, 0.2)", "rgba(250, 204, 21, 0.0)");
      new Chart(ctx, {
        type: "line",
        data: {
          labels: data.labels || [],
          datasets: [
            {
              label: "BMI",
              data: data.bmis || [],
              borderColor: WARNING,
              backgroundColor: grad,
              fill: true,
              tension: 0.35,
              borderWidth: 2.6,
              pointRadius: 5,
              pointBackgroundColor: SURFACE,
              pointBorderColor: WARNING,
              pointBorderWidth: 2.5,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false }, tooltip: baseTooltip() },
          scales: baseScaleOptions(""),
        },
      });
    }
  };

  window.initReportCharts = function (data) {
    if (!data || !data.labels) return;
    renderRevenueChart("repRevenueChart", data.labels, data.revenue, data.currency);
    renderAttendanceChart("repAttendanceChart", data.labels, data.attendance);
    renderStatusChart("repStatusChart", data.membership_status);
    renderRegistrationsChart("repRegistrationsChart", data.labels, data.registrations);
    renderFitnessDualChart("repFitnessChart", data.fitness);

    const sel = document.getElementById("reportMemberSelect");
    if (sel) {
      sel.addEventListener("change", () => {
        const mid = sel.value;
        fetch(`/api/fitness/${encodeURIComponent(mid)}`)
          .then((r) => r.json())
          .then((fitnessData) => {
            renderFitnessDualChart("repFitnessChart", fitnessData);
          })
          .catch(() => {
            sel.form.submit();
          });
      });
    }
  };
})();
