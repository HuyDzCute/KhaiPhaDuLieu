const PAGE_META = {
  tracker: {
    title: "Theo dõi học tập",
    subtitle: "Ghi nhật ký học theo ngày, tổng hợp dashboard giờ học và bài tập đã hoàn thành.",
  },
  predict: {
    title: "Dự đoán điểm số",
    subtitle: "Nhập thông tin học tập để dự đoán điểm tổng (overall_score) và lưu lịch sử.",
  },
  eda: {
    title: "Phân tích dữ liệu (EDA)",
    subtitle: "Tổng quan dữ liệu, kiểm tra thiếu, phân phối điểm và mối liên hệ giữa các biến.",
  },
  history: {
    title: "Lịch sử",
    subtitle: "Xem và tải lịch sử dự đoán / nhật ký học tập.",
  },
};

const charts = {};
let edaCache = null;

function afterPageVisible(callback) {
  requestAnimationFrame(() => {
    requestAnimationFrame(callback);
  });
}

function showEdaLoading(show) {
  const loading = document.getElementById("eda-loading");
  const content = document.getElementById("eda-content");
  if (loading) loading.classList.toggle("hidden", !show);
  if (content) content.classList.toggle("loading-blur", show);
}

function setChartPlaceholder(canvasId, message) {
  destroyChart(canvasId);
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  const box = canvas.closest(".chart-box");
  if (!box) return;
  canvas.style.display = "none";
  let note = box.querySelector(".chart-empty");
  if (!note) {
    note = document.createElement("div");
    note.className = "chart-empty";
    box.appendChild(note);
  }
  note.textContent = message;
  note.classList.remove("hidden");
}

function clearChartPlaceholder(canvasId) {
  const canvas = document.getElementById(canvasId);
  if (!canvas) return;
  canvas.style.display = "block";
  canvas.closest(".chart-box")?.querySelector(".chart-empty")?.remove();
}

const CHART_THEME = {
  grid: "rgba(34, 211, 238, 0.1)",
  tick: "#94a3b8",
  title: "#cbd5e1",
};

if (typeof Chart !== "undefined") {
  Chart.defaults.color = CHART_THEME.tick;
  Chart.defaults.borderColor = CHART_THEME.grid;
  Chart.defaults.backgroundColor = "transparent";
}

function chartBaseOptions(extra = {}) {
  const scaleDefaults = {
    ticks: { color: CHART_THEME.tick, font: { family: "'Be Vietnam Pro', sans-serif", size: 11 } },
    grid: { color: CHART_THEME.grid },
    border: { color: "rgba(148, 163, 184, 0.2)" },
  };
  return {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: {
          color: CHART_THEME.title,
          font: { family: "'Be Vietnam Pro', sans-serif", size: 12 },
          padding: 16,
        },
      },
      tooltip: {
        backgroundColor: "#1e293b",
        titleColor: "#f1f5f9",
        bodyColor: "#cbd5e1",
        borderColor: "rgba(148, 163, 184, 0.25)",
        borderWidth: 1,
        padding: 12,
        cornerRadius: 10,
      },
    },
    scales: {
      x: { ...scaleDefaults },
      y: { ...scaleDefaults, beginAtZero: true },
    },
    ...extra,
  };
}

function $(sel) {
  return document.querySelector(sel);
}

function showToast(message, type = "success") {
  const el = $("#toast");
  el.textContent = message;
  el.className = `toast ${type}`;
  setTimeout(() => el.classList.add("hidden"), 2800);
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) {
    window.location.href = data.redirect || "/login";
    throw new Error(data.error || "Vui lòng đăng nhập.");
  }
  if (!res.ok) throw new Error(data.error || `Lỗi ${res.status}`);
  return data;
}

function applyUserProfile(user) {
  if (!user) return;
  const nameEl = document.getElementById("user-display-name");
  const roleEl = document.getElementById("user-role");
  const avatarEl = document.getElementById("user-avatar");
  const studentName = document.getElementById("student-name");
  const className = document.getElementById("class-name");
  if (nameEl) nameEl.textContent = user.display_name || "—";
  if (roleEl) roleEl.textContent = user.role_label || "";
  if (avatarEl && user.display_name) avatarEl.textContent = user.display_name.trim()[0].toUpperCase();
  if (studentName && user.role === "student") studentName.value = user.display_name || "";
  if (className && user.class_name && user.class_name !== "—") className.value = user.class_name;
}

async function initAuth() {
  try {
    const data = await api("/api/auth/me");
    applyUserProfile(data.user);
  } catch {
    /* redirect handled in api() */
  }
}

async function logout() {
  try {
    const data = await api("/api/auth/logout", { method: "POST", body: "{}" });
    window.location.href = data.redirect || "/login";
  } catch (err) {
    showToast(err.message, "error");
  }
}

function tableCellClass(column) {
  if (/điểm/i.test(column)) return "cell-score";
  if (/thời gian|ngày/i.test(column)) return "cell-time";
  return "";
}

function renderTable(container, rows) {
  if (!rows || rows.length === 0) {
    container.innerHTML = '<div class="placeholder-card">Chưa có dữ liệu.</div>';
    return;
  }
  const cols = Object.keys(rows[0]);
  const head = cols.map((c) => `<th>${c}</th>`).join("");
  const body = rows
    .map(
      (row) =>
        `<tr>${cols
          .map((c) => {
            const cls = tableCellClass(c);
            return `<td${cls ? ` class="${cls}"` : ""}>${row[c] ?? ""}</td>`;
          })
          .join("")}</tr>`
    )
    .join("");
  container.innerHTML = `<table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table>`;
}

function resizeAllCharts() {
  requestAnimationFrame(() => {
    Object.values(charts).forEach((chart) => {
      try {
        chart.resize();
      } catch {
        /* chart destroyed */
      }
    });
  });
}

function renderKpis(container, items) {
  container.innerHTML = items
    .map(
      (k) => `
    <div class="kpi">
      <div class="label">${k.label}</div>
      <div class="value">${k.value}</div>
      ${k.hint ? `<div class="hint">${k.hint}</div>` : ""}
    </div>`
    )
    .join("");
}

function destroyChart(id) {
  if (charts[id]) {
    charts[id].destroy();
    delete charts[id];
  }
}

function lineChart(canvasId, labels, datasets) {
  if (!labels?.length) {
    setChartPlaceholder(canvasId, "Chưa có dữ liệu để vẽ biểu đồ.");
    return;
  }
  clearChartPlaceholder(canvasId);
  destroyChart(canvasId);
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  const styled = datasets.map((ds, i) => ({
    ...ds,
    borderWidth: 2.5,
    pointRadius: 4,
    pointHoverRadius: 6,
    tension: ds.tension ?? 0.35,
    fill: false,
    borderColor: ds.borderColor || (i === 0 ? "#6366f1" : "#f472b6"),
    backgroundColor: ds.backgroundColor || (i === 0 ? "#6366f1" : "#f472b6"),
  }));
  charts[canvasId] = new Chart(ctx, {
    type: "line",
    data: { labels, datasets: styled },
    options: chartBaseOptions({
      plugins: { legend: { position: "bottom" } },
    }),
  });
}

function barChart(canvasId, labels, values) {
  if (!labels?.length) {
    setChartPlaceholder(canvasId, "Chưa có dữ liệu phân phối.");
    return;
  }
  clearChartPlaceholder(canvasId);
  destroyChart(canvasId);
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  charts[canvasId] = new Chart(ctx, {
    type: "bar",
    data: {
      labels,
      datasets: [
        {
          label: "Số lượng",
          data: values,
          backgroundColor: "rgba(34, 211, 238, 0.75)",
          hoverBackgroundColor: "#34d399",
          borderRadius: 6,
          borderSkipped: false,
          categoryPercentage: 0.85,
          barPercentage: 0.9,
          maxBarThickness: 56,
        },
      ],
    },
    options: chartBaseOptions({
      plugins: { legend: { display: false } },
      layout: { padding: { top: 12, right: 12, bottom: 4, left: 8 } },
      scales: {
        x: {
          ticks: { color: CHART_THEME.tick, autoSkip: false, maxRotation: 45, minRotation: 0 },
          grid: { display: false },
        },
        y: {
          ticks: { color: CHART_THEME.tick },
          grid: { color: CHART_THEME.grid },
          beginAtZero: true,
        },
      },
    }),
  });
}

function scatterChart(canvasId, points, color) {
  if (!points?.length) {
    setChartPlaceholder(canvasId, "Chưa đủ dữ liệu để vẽ scatter.");
    return;
  }
  clearChartPlaceholder(canvasId);
  destroyChart(canvasId);
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  charts[canvasId] = new Chart(ctx, {
    type: "scatter",
    data: {
      datasets: [
        {
          data: points.map((p) => ({ x: p.x, y: p.y })),
          backgroundColor: color,
          pointRadius: 3,
          pointHoverRadius: 5,
        },
      ],
    },
    options: chartBaseOptions({
      plugins: { legend: { display: false } },
      scales: {
        x: {
          ticks: { color: CHART_THEME.tick },
          grid: { color: CHART_THEME.grid },
          title: { display: false },
        },
        y: {
          ticks: { color: CHART_THEME.tick },
          grid: { color: CHART_THEME.grid },
          beginAtZero: false,
        },
      },
    }),
  });
}

function areaChart(canvasId, labels, values) {
  if (!labels?.length) {
    setChartPlaceholder(canvasId, "Chưa có lịch sử dự đoán.");
    return;
  }
  clearChartPlaceholder(canvasId);
  destroyChart(canvasId);
  const ctx = document.getElementById(canvasId);
  if (!ctx) return;
  charts[canvasId] = new Chart(ctx, {
    type: "line",
    data: {
      labels,
      datasets: [
        {
          label: "Điểm dự đoán",
          data: values,
          fill: true,
          backgroundColor: "rgba(34, 211, 238, 0.2)",
          borderColor: "#22d3ee",
          pointBackgroundColor: "#22d3ee",
          pointRadius: 4,
          tension: 0.35,
          borderWidth: 2.5,
        },
      ],
    },
    options: chartBaseOptions({ plugins: { legend: { display: false } } }),
  });
}

async function setPage(page) {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.page === page);
  });
  document.querySelectorAll(".page").forEach((sec) => {
    sec.classList.toggle("active", sec.id === `page-${page}`);
  });
  const meta = PAGE_META[page];
  $("#page-header h1").textContent = meta.title;
  $("#page-header p").textContent = meta.subtitle;

  if (page === "tracker") await loadStudy();
  else if (page === "predict") await loadPredict();
  else if (page === "eda") await loadEda(false);
  else if (page === "history") await loadHistory();
}

async function loadStudy() {
  const data = await api("/api/study");
  renderKpis($("#study-kpis"), [
    { label: "Số ngày theo dõi", value: data.kpis.days, hint: "Đếm số ngày có ghi nhật ký" },
    { label: "Tổng giờ học", value: data.kpis.hours, hint: "Cộng dồn theo nhật ký" },
    { label: "Tổng bài tập", value: data.kpis.assignments, hint: "Cộng dồn theo nhật ký" },
  ]);
  renderTable($("#study-log-table"), data.logs);

  afterPageVisible(() => {
    const daily = data.daily_chart || [];
    lineChart(
      "chart-daily",
      daily.map((d) => d.date),
      [
        { label: "Thời gian học (giờ)", data: daily.map((d) => d.study_hours), borderColor: "#818cf8" },
        { label: "Số bài tập hoàn thành", data: daily.map((d) => d.assignments), borderColor: "#f472b6" },
      ]
    );

    const pred = data.pred_chart || [];
    areaChart(
      "chart-pred-timeline",
      pred.map((p) => p.timestamp.replace("T", " ").slice(0, 16)),
      pred.map((p) => p.score)
    );
    resizeAllCharts();
  });
}

async function loadPredictSchema() {
  return api("/api/predict/schema");
}

function buildPredictForm(fields) {
  const form = $("#predict-form");
  form.innerHTML = fields
    .map((f) => {
      if (f.type === "select") {
        const opts = f.options
          .map((o) => `<option value="${o.value}" ${o.value === f.default ? "selected" : ""}>${o.label}</option>`)
          .join("");
        return `<label class="field"><span>${f.label}</span><select name="${f.name}">${opts}</select></label>`;
      }
      const step = f.step ?? 1;
      const val = f.default ?? 0;
      return `<label class="field"><span>${f.label}</span><input type="number" name="${f.name}" min="${f.min}" max="${f.max}" step="${step}" value="${val}" /></label>`;
    })
    .join("");
}

async function loadPredict() {
  try {
    const schema = await loadPredictSchema();
    buildPredictForm(schema.fields);

    if (schema.metrics) {
      renderKpis($("#model-kpis"), [
        { label: "MAE", value: schema.metrics.mae.toFixed(2), hint: "Sai số tuyệt đối trung bình" },
        { label: "RMSE", value: schema.metrics.rmse.toFixed(2), hint: "Sai số căn bậc hai trung bình" },
        { label: "R²", value: schema.metrics.r2.toFixed(3), hint: "Mức giải thích phương sai" },
      ]);
    } else {
      $("#model-kpis").innerHTML = '<div class="alert warn">Chưa có metrics.json — hãy chạy train.</div>';
    }

    const gradeRows = (schema.grade_scale || []).map((g) => ({
      "Xếp loại": g.grade,
      "Khoảng điểm": g.range,
      "Đánh giá": g.label,
    }));
    renderTable($("#grade-table"), gradeRows);

    const hist = await api("/api/history/predictions");
    renderTable($("#pred-history-mini"), (hist.rows || []).slice(-20));
  } catch (err) {
    $("#predict-form").innerHTML = `<div class="alert warn">${err.message}</div>`;
  }
}

async function runPredictClick() {
  const form = $("#predict-form");
  const payload = {};
  form.querySelectorAll("input, select").forEach((el) => {
    if (el.name) {
      payload[el.name] = el.type === "number" ? Number(el.value) : el.value;
    }
  });
  try {
    const result = await api("/api/predict", { method: "POST", body: JSON.stringify(payload) });
    $("#predict-placeholder").classList.add("hidden");
    $("#predict-result").classList.remove("hidden");
    $("#result-score").textContent = result.score.toFixed(1);
    $("#result-grade").textContent = result.grade;
    showToast("Đã dự đoán và lưu lịch sử.");
    const hist = await api("/api/history/predictions");
    renderTable($("#pred-history-mini"), (hist.rows || []).slice(-20));
  } catch (err) {
    showToast(err.message, "error");
  }
}

function renderEdaCharts(data) {
  barChart(
    "chart-histogram",
    data.histogram.map((h) => h.bin),
    data.histogram.map((h) => h.count)
  );

  const s1 = data.scatter.study_hours;
  const s2 = data.scatter.assignments;
  $("#scatter-title-1").textContent = `${s1.label_x} ↔ ${s1.label_y}`;
  $("#scatter-title-2").textContent = `${s2.label_x} ↔ ${s2.label_y}`;
  scatterChart("chart-scatter-1", s1.points, "rgba(52, 211, 153, 0.7)");
  scatterChart("chart-scatter-2", s2.points, "rgba(251, 191, 36, 0.75)");
  resizeAllCharts();
}

function renderEdaTables(data) {
  const sampleHint =
    data.overview.sample_rows < data.overview.rows
      ? `Phân tích trên mẫu ${data.overview.sample_rows.toLocaleString("vi-VN")} / ${data.overview.rows.toLocaleString("vi-VN")} dòng`
      : "Toàn bộ tập dữ liệu";

  renderKpis($("#eda-overview"), [
    { label: "Tổng số dòng", value: data.overview.rows.toLocaleString("vi-VN"), hint: sampleHint },
    { label: "Số cột", value: data.overview.columns },
    { label: "Số cột số", value: data.overview.numeric_columns },
  ]);

  const missingEl = $("#eda-missing");
  if (!data.missing.length) {
    missingEl.innerHTML = '<div class="alert">Không phát hiện dữ liệu thiếu.</div>';
  } else {
    renderTable(missingEl, data.missing.map((m) => ({ Cột: m.column, "Số lượng thiếu": m.count })));
  }

  if (data.describe.length) {
    renderTable($("#eda-describe"), data.describe);
  }

  renderTable(
    $("#eda-correlation"),
    data.correlation.map((c) => ({ Biến: c.variable, "Tương quan": c.value.toFixed(3) }))
  );
}

async function loadEda(force = false) {
  showEdaLoading(true);
  try {
    if (!edaCache || force) {
      edaCache = await api("/api/eda");
    }
    renderEdaTables(edaCache);
    afterPageVisible(() => renderEdaCharts(edaCache));
  } catch (err) {
    showToast(err.message, "error");
  } finally {
    showEdaLoading(false);
  }
}

async function loadHistory() {
  const pred = await api("/api/history/predictions");
  const study = await api("/api/history/study");
  renderTable($("#history-pred-table"), pred.rows || []);
  renderTable($("#history-study-table"), study.rows || []);
}

function initNav() {
  document.querySelectorAll(".nav-item").forEach((btn) => {
    btn.addEventListener("click", () => {
      void setPage(btn.dataset.page);
    });
  });

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", () => {
      document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      tab.classList.add("active");
      document.getElementById(tab.dataset.tab === "pred" ? "hist-pred" : "hist-study").classList.add("active");
    });
  });
}

function initForms() {
  const dateInput = document.querySelector('#study-form input[name="date"]');
  if (dateInput) dateInput.value = new Date().toISOString().slice(0, 10);

  $("#study-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    try {
      const data = await api("/api/study", {
        method: "POST",
        body: JSON.stringify({
          date: fd.get("date"),
          study_hours: fd.get("study_hours"),
          assignments_completed: fd.get("assignments_completed"),
          note: fd.get("note") || "",
        }),
      });
      showToast(data.warning || "Đã lưu nhật ký học tập.", data.warning ? "error" : "success");
      await loadStudy();
    } catch (err) {
      showToast(err.message, "error");
    }
  });

  $("#btn-predict").addEventListener("click", runPredictClick);

  const goal = $("#goal-score");
  const goalVal = $("#goal-value");
  goal.addEventListener("input", () => {
    goalVal.textContent = goal.value;
  });

  document.getElementById("btn-logout")?.addEventListener("click", logout);
}

document.addEventListener("DOMContentLoaded", () => {
  initNav();
  initForms();
  void initAuth().then(() => setPage("tracker"));
});

window.addEventListener("resize", () => resizeAllCharts());
