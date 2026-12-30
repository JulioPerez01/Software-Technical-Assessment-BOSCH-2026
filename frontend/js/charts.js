// Chart.js receives batch values and display-only score bins.
const blue = "#306bea";
const orange = "#f37832";
const charts = new Map();
const grid = { color: "#e6ebf3", drawTicks: false };
const axis = { border: { display: false }, ticks: { padding: 9, color: "#526480" } };

function draw(id, type, data, options, plugins = []) {
  const element = document.getElementById(id);
  const existing = charts.get(id);
  if (existing?.canvas === element && existing.config.type === type) {
    existing.data = data;
    existing.options = { ...existing.config.options, ...options };
    existing.update("none");
    return;
  }
  existing?.destroy();
  charts.set(id, new Chart(element, {
    type, data, plugins,
    options: { responsive: true, maintainAspectRatio: false, animation: false,
      font: { family: "Inter, sans-serif" }, ...options },
  }));
}

export function clearCharts() {
  charts.forEach(chart => chart.destroy());
  charts.clear();
}

export function removeDetailCharts() {
  for (const [id, chart] of charts) {
    if (chart.canvas.closest("#analysis-detail")) {
      chart.destroy();
      charts.delete(id);
    }
  }
}

export function detailPlot(id, labels, datasets, mode) {
  const palette = [blue, "#059787", "#7c55c7", orange, "#53809e", "#c23c5c"];
  const donut = mode === "donut";
  const stacked = mode === "stacked";
  const settings = {
    indexAxis: mode === "horizontal" ? "y" : "x",
    plugins: { legend: { display: donut || datasets.length > 1, position: "bottom" } },
  };
  if (!donut) {
    settings.scales = {
      x: { ...axis, stacked, grid: { display: false }, beginAtZero: true },
      y: { ...axis, stacked, grid, beginAtZero: true },
    };
    if (mode === "pareto") {
      settings.scales.share = { ...axis, position: "right", min: 0, max: 100,
        ticks: { callback: n => n + "%" }, grid: { display: false } };
    }
  }
  draw(id, donut ? "doughnut" : "bar", {
    labels,
    datasets: datasets.map((series, i) => ({
      borderRadius: 3, maxBarThickness: 46,
      backgroundColor: donut ? ["#059787", "#db4845", "#f29435", "#8293aa"] : palette[i % palette.length],
      ...series,
    })),
  }, settings);
}

const labels = {
  id: "counts",
  afterDatasetsDraw(chart) {
    const ctx = chart.ctx;
    const horizontal = chart.options.indexAxis === "y";
    ctx.save();
    ctx.font = "600 11px Inter, sans-serif";
    ctx.textAlign = horizontal ? "left" : "center";
    ctx.fillStyle = "#2c405c";
    chart.getDatasetMeta(0).data.forEach(({ x, y }, index) => {
      ctx.fillText(chart.data.datasets[0].data[index].toLocaleString("en-US"),
        x + (horizontal ? 6 : 0), y + (horizontal ? 4 : -7));
    });
    ctx.restore();
  },
};

export function bars(id, entries) {
  const horizontal = matchMedia("(max-width: 560px)").matches;
  const production = id === "production";
  const category = { ...axis, grid: { display: false }, ticks: { ...axis.ticks,
    autoSkip: false, font: { size: 11 }, maxRotation: 45 } };
  const value = { ...axis, grid, beginAtZero: true, grace: "13%",
    ticks: { ...axis.ticks, precision: 0, maxTicksLimit: 7 } };
  draw(id, "bar", {
    labels: entries.map(([key]) => key === "unassigned" ? "Unassigned" : key),
    datasets: [{
      label: production ? "Records" : "Anomalies",
      data: entries.map(([, count]) => count),
      backgroundColor: entries.map(([key]) => key === "unassigned" ? "#8194b0" : production ? blue : orange),
      borderRadius: 5, maxBarThickness: 44, barPercentage: .82, minBarLength: 2,
    }],
  }, {
    indexAxis: horizontal ? "y" : "x",
    layout: { padding: { right: horizontal ? 28 : 0, top: 10 } },
    plugins: { legend: { display: false } },
    scales: horizontal ? { x: value, y: category } : { x: category, y: value },
  }, [labels]);
}

export function ring(model) {
  draw("ratio", "doughnut", {
    labels: ["Normal", "Anomalous"],
    datasets: [{ data: [model.normal_records, model.total_anomalies],
      backgroundColor: [blue, orange], borderWidth: 0, spacing: 3, borderRadius: 3 }],
  }, { cutout: "76%", plugins: { legend: { display: false } } });
}

export function detectionCharts(model) {
  bars("counts", Object.entries(model.anomalies_by_machine));
  const series = [
    ["Anomalous", model.anomalies, "#e66323cb"],
    ["Normal", model.normal_points, "#2863dc7a"],
  ];
  const scale = text => ({ ...axis, grid, title: { display: true, text } });
  draw("scatter", "scatter", {
    datasets: series.map(([label, points, color]) => ({
      label, data: points.map(p => ({ x: p.cycle_time, y: p.temperature, row: p.source_row,
        machine: p.machine_id, score: p.anomaly_score })),
      pointRadius: 3, borderWidth: 0, backgroundColor: color,
    })),
  }, {
    scales: { x: scale("Cycle time"), y: scale("Temperature") },
    plugins: {
      legend: { labels: { usePointStyle: true, boxHeight: 7 } },
      tooltip: { mode: "nearest", callbacks: { label: ({ raw: p }) =>
        [p.machine + " · Row " + p.row, "Cycle " + p.x + " · Temperature " + p.y,
          "Score " + p.score.toFixed(5)] } },
    },
  });

  // Fixed-width bins anchored at zero preserve the decision boundary.
  const bins = new Map();
  for (const [, points] of series) {
    for (const point of points) {
      const key = Math.floor(point.anomaly_score * 40);
      bins.set(key, (bins.get(key) || 0) + 1);
    }
  }
  const keys = [...bins.keys()];
  const start = Math.min(...keys);
  const width = Math.max(...keys) - start + 1;
  const range = Array.from({length: width}, (_, i) => i + start);
  draw("scores", "bar", {
    labels: range.map(k => (k / 40).toFixed(3)),
    datasets: [{ label: "Records", data: range.map(k => bins.get(k) || 0),
      backgroundColor: range.map(k => k < 0 ? orange : blue), categoryPercentage: 1 }],
  }, { plugins: { legend: { display: false } },
    scales: { x: { ...scale("Decision score · lower bound of each 0.025 interval"), grid: {display:false} },
      y: { ...scale("Records"), beginAtZero: true } } });
}
