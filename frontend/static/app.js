/* ═══════════════════════════════════════════════════════════════════════════
   Plant Location Optimizer — Ashok Leyland
   Main Application JavaScript
   ═══════════════════════════════════════════════════════════════════════════ */

'use strict';

// ── Constants ──────────────────────────────────────────────────────────────
const CRITERIA = ['vendor_base', 'manpower', 'capex', 'govt_tax', 'logistics', 'economies_scale'];
const CRITERIA_LABELS = {
  vendor_base: 'Vendor Base',
  manpower: 'Manpower',
  capex: 'CAPEX',
  govt_tax: 'Govt/Tax',
  logistics: 'Logistics',
  economies_scale: 'Economies of Scale',
};

const COLORS = {
  orange: '#e8611a',
  orangeLight: '#f07a3a',
  navy: '#1b2a4a',
  navyLight: '#2e4270',
  green: '#22c55e',
  yellow: '#eab308',
  red: '#ef4444',
  text: '#e8edf8',
  textMuted: '#8a9fd0',
  border: 'rgba(90,116,176,0.25)',
};

const CHART_PALETTE = [
  '#e8611a', '#f07a3a', '#f5a070',
  '#3a5490', '#5a74b0', '#8a9fd0',
  '#22c55e', '#eab308', '#ef4444',
  '#a855f7', '#06b6d4', '#f43f5e',
];

// ── State ──────────────────────────────────────────────────────────────────
let state = {
  weights: { vendor_base: 16.67, manpower: 16.67, capex: 16.67, govt_tax: 16.67, logistics: 16.67, economies_scale: 16.65 },
  constraints: { vendor_base_min: 0, manpower_min: 0, capex_min: 0, govt_tax_min: 0, logistics_min: 0, economies_scale_min: 0 },
  scenario: 'base',
  customData: null,
  rankings: [],
  sortKey: 'rank',
  sortDir: 'asc',
  charts: {},
};

// ── Init ───────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  buildWeightSliders();
  buildConstraintSliders();
  setupUploadZone();
  setupScenarioCards();
  updateWeightDisplay();
});

// ── Weight Sliders ─────────────────────────────────────────────────────────
function buildWeightSliders() {
  const container = document.getElementById('slidersContainer');
  container.innerHTML = '';
  CRITERIA.forEach(crit => {
    const val = state.weights[crit];
    const row = document.createElement('div');
    row.className = 'slider-row';
    row.innerHTML = `
      <div class="slider-label-row">
        <span class="slider-label">${CRITERIA_LABELS[crit]}</span>
        <span class="slider-value" id="wval_${crit}">${val.toFixed(1)}%</span>
      </div>
      <input type="range" id="wslider_${crit}" min="0" max="100" step="0.5"
             value="${val}" oninput="onWeightChange('${crit}', this.value)" />
    `;
    container.appendChild(row);
  });
}

function onWeightChange(changedCrit, rawVal) {
  const newVal = parseFloat(rawVal);
  state.weights[changedCrit] = newVal;

  // Auto-balance: distribute remaining weight proportionally among others
  const others = CRITERIA.filter(c => c !== changedCrit);
  const remaining = 100 - newVal;
  const otherSum = others.reduce((s, c) => s + state.weights[c], 0);

  if (otherSum > 0) {
    others.forEach(c => {
      state.weights[c] = (state.weights[c] / otherSum) * remaining;
    });
  } else {
    const share = remaining / others.length;
    others.forEach(c => { state.weights[c] = share; });
  }

  // Clamp negatives
  CRITERIA.forEach(c => { if (state.weights[c] < 0) state.weights[c] = 0; });

  updateWeightDisplay();
}

function updateWeightDisplay() {
  const total = CRITERIA.reduce((s, c) => s + state.weights[c], 0);

  CRITERIA.forEach(crit => {
    const slider = document.getElementById(`wslider_${crit}`);
    const valEl = document.getElementById(`wval_${crit}`);
    if (slider) slider.value = state.weights[crit];
    if (valEl) valEl.textContent = state.weights[crit].toFixed(1) + '%';
  });

  const totalEl = document.getElementById('weightTotal');
  const fillEl = document.getElementById('weightProgressFill');
  if (totalEl) {
    totalEl.textContent = total.toFixed(1) + '%';
    totalEl.className = 'weight-total-value';
    if (total > 101) totalEl.classList.add('over');
    else if (total < 99) totalEl.classList.add('under');
  }
  if (fillEl) fillEl.style.width = Math.min(total, 100) + '%';
}

function resetWeights() {
  const equal = 100 / CRITERIA.length;
  CRITERIA.forEach(c => { state.weights[c] = equal; });
  updateWeightDisplay();
}

function normalizeWeights() {
  const total = CRITERIA.reduce((s, c) => s + state.weights[c], 0);
  if (total === 0) return resetWeights();
  CRITERIA.forEach(c => { state.weights[c] = (state.weights[c] / total) * 100; });
  updateWeightDisplay();
}

// ── Constraint Sliders ─────────────────────────────────────────────────────
function buildConstraintSliders() {
  const container = document.getElementById('constraintsContainer');
  container.innerHTML = '';
  CRITERIA.forEach(crit => {
    const key = `${crit}_min`;
    const val = state.constraints[key] || 0;
    const row = document.createElement('div');
    row.className = 'constraint-row';
    row.innerHTML = `
      <div class="constraint-label-row">
        <span>${CRITERIA_LABELS[crit]} min</span>
        <span class="constraint-value" id="cval_${crit}">${val.toFixed(0)}</span>
      </div>
      <input type="range" id="cslider_${crit}" min="0" max="80" step="1"
             value="${val}" oninput="onConstraintChange('${crit}', this.value)" />
    `;
    container.appendChild(row);
  });
}

function onConstraintChange(crit, rawVal) {
  const key = `${crit}_min`;
  state.constraints[key] = parseFloat(rawVal);
  const valEl = document.getElementById(`cval_${crit}`);
  if (valEl) valEl.textContent = parseFloat(rawVal).toFixed(0);
}

// ── Scenario Cards ─────────────────────────────────────────────────────────
function setupScenarioCards() {
  document.querySelectorAll('.scenario-card').forEach(card => {
    card.addEventListener('click', () => {
      document.querySelectorAll('.scenario-card').forEach(c => c.classList.remove('active'));
      card.classList.add('active');
      state.scenario = card.dataset.scenario;
      const radio = card.querySelector('input[type="radio"]');
      if (radio) radio.checked = true;
    });
  });
}

// ── File Upload ────────────────────────────────────────────────────────────
function setupUploadZone() {
  const zone = document.getElementById('uploadZone');
  const input = document.getElementById('fileInput');

  zone.addEventListener('click', () => input.click());

  zone.addEventListener('dragover', e => {
    e.preventDefault();
    zone.classList.add('drag-over');
  });

  zone.addEventListener('dragleave', () => zone.classList.remove('drag-over'));

  zone.addEventListener('drop', e => {
    e.preventDefault();
    zone.classList.remove('drag-over');
    const file = e.dataTransfer.files[0];
    if (file) handleFileUpload(file);
  });

  input.addEventListener('change', () => {
    if (input.files[0]) handleFileUpload(input.files[0]);
  });
}

async function handleFileUpload(file) {
  const statusText = document.getElementById('uploadStatusText');
  const statusBox = document.getElementById('uploadStatus');

  statusBox.style.background = 'rgba(234,179,8,0.08)';
  statusBox.style.borderColor = 'rgba(234,179,8,0.3)';
  statusBox.style.color = '#eab308';
  statusText.textContent = `Uploading ${file.name}…`;

  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await fetch('/upload', { method: 'POST', body: formData });
    const json = await res.json();

    if (json.success) {
      state.customData = json.data;
      statusBox.style.background = 'rgba(34,197,94,0.08)';
      statusBox.style.borderColor = 'rgba(34,197,94,0.2)';
      statusBox.style.color = '#22c55e';
      statusText.textContent = `✓ ${file.name} — ${json.total} locations loaded`;
    } else {
      throw new Error(json.error);
    }
  } catch (err) {
    statusBox.style.background = 'rgba(239,68,68,0.08)';
    statusBox.style.borderColor = 'rgba(239,68,68,0.2)';
    statusBox.style.color = '#ef4444';
    statusText.textContent = `✗ Upload failed: ${err.message}`;
    state.customData = null;
  }
}

// ── Run Optimization ───────────────────────────────────────────────────────
async function runOptimization() {
  const overlay = document.getElementById('loadingOverlay');
  const pill = document.getElementById('statusPill');
  const runBtn = document.getElementById('runBtn');

  overlay.classList.add('active');
  pill.textContent = 'Running…';
  pill.className = 'status-pill running';
  runBtn.disabled = true;

  const payload = {
    weights: { ...state.weights },
    constraints: { ...state.constraints },
    scenario: state.scenario,
    data: state.customData || null,
  };

  try {
    const res = await fetch('/optimize', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const json = await res.json();

    if (!json.success) throw new Error(json.error);

    state.rankings = json.rankings;
    renderResults(json);

    pill.textContent = 'Complete';
    pill.className = 'status-pill';
  } catch (err) {
    alert('Optimization failed: ' + err.message);
    pill.textContent = 'Error';
    pill.className = 'status-pill';
    pill.style.color = '#ef4444';
  } finally {
    overlay.classList.remove('active');
    runBtn.disabled = false;
  }
}

// ── Render Results ─────────────────────────────────────────────────────────
function renderResults(data) {
  document.getElementById('emptyState').style.display = 'none';
  const resultsArea = document.getElementById('resultsArea');
  resultsArea.style.display = 'block';

  // Stats bar
  document.getElementById('statTotal').textContent = data.total_locations;
  document.getElementById('statFeasible').textContent = data.feasible_locations;
  const topScore = data.rankings[0] ? data.rankings[0].composite_score.toFixed(1) : '—';
  document.getElementById('statTopScore').textContent = topScore;
  document.getElementById('statScenario').textContent =
    data.scenario.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase());

  renderTop5Cards(data.rankings);
  renderBarChart(data.rankings);
  renderRadarChart(data.rankings);
  renderScatterChart(data.rankings);
  renderScenarioChart(data.rankings);
  renderTable(data.rankings);
}

// ── Top 5 Cards ────────────────────────────────────────────────────────────
function renderTop5Cards(rankings) {
  const grid = document.getElementById('top5Grid');
  const top5 = rankings.filter(r => r.feasible).slice(0, 5);
  grid.innerHTML = '';

  top5.forEach((r, i) => {
    const card = document.createElement('div');
    card.className = `rec-card${i === 0 ? ' rank-1' : ''}`;

    const badgeClass = i === 0 ? 'rank-badge gold' : 'rank-badge';
    const riskClass = `rec-risk risk-${r.risk_level.toLowerCase()}`;

    card.innerHTML = `
      <div class="${badgeClass}">${r.rank}</div>
      <div class="rec-location" title="${r.location}">${r.location}</div>
      <div class="rec-state">${r.state} · ${r.region}</div>
      <div class="rec-score">${r.composite_score.toFixed(1)}</div>
      <div class="rec-score-label">Composite Score</div>
      <span class="${riskClass}">${r.risk_level} Risk</span>
      <div class="rec-ci">CI: ${r.ci_lower.toFixed(1)} – ${r.ci_upper.toFixed(1)}</div>
    `;
    grid.appendChild(card);
  });
}

// ── Bar Chart ──────────────────────────────────────────────────────────────
function renderBarChart(rankings) {
  const ctx = document.getElementById('barChart').getContext('2d');
  if (state.charts.bar) state.charts.bar.destroy();

  const sorted = [...rankings].sort((a, b) => b.composite_score - a.composite_score);
  const labels = sorted.map(r => r.location);
  const scores = sorted.map(r => r.composite_score);
  const bgColors = sorted.map((r, i) => {
    if (i === 0) return '#ffd700';
    if (i === 1) return '#c0c0c0';
    if (i === 2) return '#cd7f32';
    return r.feasible ? COLORS.orange : 'rgba(239,68,68,0.5)';
  });

  state.charts.bar = new Chart(ctx, {
    type: 'bar',
    data: {
      labels,
      datasets: [{
        label: 'Composite Score',
        data: scores,
        backgroundColor: bgColors,
        borderRadius: 4,
        borderSkipped: false,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: COLORS.navy,
          titleColor: COLORS.text,
          bodyColor: COLORS.textMuted,
          borderColor: COLORS.border,
          borderWidth: 1,
          callbacks: {
            label: ctx => ` Score: ${ctx.parsed.y.toFixed(2)}`,
          },
        },
      },
      scales: {
        x: {
          ticks: {
            color: COLORS.textMuted,
            font: { size: 10 },
            maxRotation: 45,
            minRotation: 30,
          },
          grid: { color: COLORS.border },
        },
        y: {
          min: 0, max: 100,
          ticks: { color: COLORS.textMuted, font: { size: 10 } },
          grid: { color: COLORS.border },
        },
      },
    },
  });

  // Set canvas height for bar chart
  document.getElementById('barChart').parentElement.style.height = '320px';
}

// ── Radar Chart ────────────────────────────────────────────────────────────
function renderRadarChart(rankings) {
  const ctx = document.getElementById('radarChart').getContext('2d');
  if (state.charts.radar) state.charts.radar.destroy();

  const top3 = rankings.filter(r => r.feasible).slice(0, 3);
  const radarLabels = Object.values(CRITERIA_LABELS);
  const radarColors = [
    { border: '#ffd700', bg: 'rgba(255,215,0,0.15)' },
    { border: COLORS.orange, bg: 'rgba(232,97,26,0.15)' },
    { border: '#8a9fd0', bg: 'rgba(138,159,208,0.15)' },
  ];

  const datasets = top3.map((r, i) => ({
    label: r.location,
    data: CRITERIA.map(c => r[c]),
    borderColor: radarColors[i].border,
    backgroundColor: radarColors[i].bg,
    borderWidth: 2,
    pointBackgroundColor: radarColors[i].border,
    pointRadius: 4,
  }));

  state.charts.radar = new Chart(ctx, {
    type: 'radar',
    data: { labels: radarLabels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'bottom',
          labels: { color: COLORS.textMuted, font: { size: 11 }, padding: 12 },
        },
        tooltip: {
          backgroundColor: COLORS.navy,
          titleColor: COLORS.text,
          bodyColor: COLORS.textMuted,
          borderColor: COLORS.border,
          borderWidth: 1,
        },
      },
      scales: {
        r: {
          min: 0, max: 100,
          ticks: { color: COLORS.textMuted, font: { size: 9 }, stepSize: 20, backdropColor: 'transparent' },
          grid: { color: COLORS.border },
          pointLabels: { color: COLORS.textMuted, font: { size: 10 } },
          angleLines: { color: COLORS.border },
        },
      },
    },
  });
}

// ── Scatter Chart ──────────────────────────────────────────────────────────
function renderScatterChart(rankings) {
  const ctx = document.getElementById('scatterChart').getContext('2d');
  if (state.charts.scatter) state.charts.scatter.destroy();

  const points = rankings.map(r => ({
    x: r.composite_score,
    y: r.monte_carlo_std,
    label: r.location,
    risk: r.risk_level,
    feasible: r.feasible,
  }));

  const colorMap = { Low: COLORS.green, Medium: COLORS.yellow, High: COLORS.red };

  state.charts.scatter = new Chart(ctx, {
    type: 'scatter',
    data: {
      datasets: [{
        label: 'Locations',
        data: points.map(p => ({ x: p.x, y: p.y })),
        backgroundColor: points.map(p => colorMap[p.risk] + 'cc'),
        borderColor: points.map(p => colorMap[p.risk]),
        borderWidth: 1,
        pointRadius: 6,
        pointHoverRadius: 8,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: COLORS.navy,
          titleColor: COLORS.text,
          bodyColor: COLORS.textMuted,
          borderColor: COLORS.border,
          borderWidth: 1,
          callbacks: {
            label: (ctx) => {
              const p = points[ctx.dataIndex];
              return [`${p.label}`, `Score: ${p.x.toFixed(1)}`, `Std Dev: ${p.y.toFixed(2)}`, `Risk: ${p.risk}`];
            },
          },
        },
      },
      scales: {
        x: {
          title: { display: true, text: 'Composite Score', color: COLORS.textMuted, font: { size: 11 } },
          ticks: { color: COLORS.textMuted, font: { size: 10 } },
          grid: { color: COLORS.border },
        },
        y: {
          title: { display: true, text: 'MC Std Deviation (Risk)', color: COLORS.textMuted, font: { size: 11 } },
          ticks: { color: COLORS.textMuted, font: { size: 10 } },
          grid: { color: COLORS.border },
        },
      },
    },
  });
}

// ── Scenario Comparison Chart ──────────────────────────────────────────────
async function renderScenarioChart(rankings) {
  const ctx = document.getElementById('scenarioChart').getContext('2d');
  if (state.charts.scenario) state.charts.scenario.destroy();

  // Use top 10 feasible locations
  const top10 = rankings.filter(r => r.feasible).slice(0, 10);
  const labels = top10.map(r => r.location);

  // Fetch scenario data for all 3 scenarios
  const scenarios = ['base', 'cost_optimized', 'growth_focused'];
  const scenarioLabels = ['Base Case', 'Cost-Optimized', 'Growth-Focused'];
  const scenarioColors = [COLORS.orange, '#3a5490', COLORS.green];

  const datasets = [];

  for (let i = 0; i < scenarios.length; i++) {
    try {
      const res = await fetch('/optimize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          weights: { ...state.weights },
          constraints: {},
          scenario: scenarios[i],
          data: state.customData || null,
        }),
      });
      const json = await res.json();
      if (!json.success) continue;

      // Map scores to top10 locations
      const scoreMap = {};
      json.rankings.forEach(r => { scoreMap[r.location] = r.composite_score; });
      const scores = top10.map(r => scoreMap[r.location] || 0);

      datasets.push({
        label: scenarioLabels[i],
        data: scores,
        backgroundColor: scenarioColors[i] + '99',
        borderColor: scenarioColors[i],
        borderWidth: 1.5,
        borderRadius: 3,
      });
    } catch (e) {
      // skip
    }
  }

  state.charts.scenario = new Chart(ctx, {
    type: 'bar',
    data: { labels, datasets },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top',
          labels: { color: COLORS.textMuted, font: { size: 11 }, padding: 14 },
        },
        tooltip: {
          backgroundColor: COLORS.navy,
          titleColor: COLORS.text,
          bodyColor: COLORS.textMuted,
          borderColor: COLORS.border,
          borderWidth: 1,
        },
      },
      scales: {
        x: {
          ticks: { color: COLORS.textMuted, font: { size: 10 }, maxRotation: 30 },
          grid: { color: COLORS.border },
        },
        y: {
          min: 0, max: 100,
          ticks: { color: COLORS.textMuted, font: { size: 10 } },
          grid: { color: COLORS.border },
        },
      },
    },
  });
}

// ── Rankings Table ─────────────────────────────────────────────────────────
function renderTable(rankings) {
  state.rankings = rankings;
  state.sortKey = 'rank';
  state.sortDir = 'asc';
  drawTable(rankings);
}

function drawTable(data) {
  const tbody = document.getElementById('rankingsBody');
  tbody.innerHTML = '';

  data.forEach(r => {
    const riskClass = `risk-badge risk-${r.risk_level.toLowerCase()}`;
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td class="td-rank">${r.rank}</td>
      <td class="td-location">${r.location}</td>
      <td>${r.state}</td>
      <td>${r.region}</td>
      <td class="score-bar-cell">
        <div class="score-bar-wrap">
          <div class="score-bar-bg"><div class="score-bar-fill" style="width:${r.composite_score}%"></div></div>
          <span class="td-score">${r.composite_score.toFixed(1)}</span>
        </div>
      </td>
      <td>${r.vendor_base.toFixed(1)}</td>
      <td>${r.manpower.toFixed(1)}</td>
      <td>${r.capex.toFixed(1)}</td>
      <td>${r.govt_tax.toFixed(1)}</td>
      <td>${r.logistics.toFixed(1)}</td>
      <td>${r.economies_scale.toFixed(1)}</td>
      <td>${r.monte_carlo_mean.toFixed(1)}</td>
      <td>${r.ci_lower.toFixed(1)}–${r.ci_upper.toFixed(1)}</td>
      <td><span class="${riskClass}">${r.risk_level}</span></td>
      <td class="${r.feasible ? 'feasible-yes' : 'feasible-no'}">${r.feasible ? '✓' : '✗'}</td>
    `;
    tbody.appendChild(tr);
  });
}

function sortTable(key) {
  if (state.sortKey === key) {
    state.sortDir = state.sortDir === 'asc' ? 'desc' : 'asc';
  } else {
    state.sortKey = key;
    state.sortDir = key === 'rank' ? 'asc' : 'desc';
  }

  const sorted = [...state.rankings].sort((a, b) => {
    let av = a[key], bv = b[key];
    if (typeof av === 'string') av = av.toLowerCase();
    if (typeof bv === 'string') bv = bv.toLowerCase();
    if (av < bv) return state.sortDir === 'asc' ? -1 : 1;
    if (av > bv) return state.sortDir === 'asc' ? 1 : -1;
    return 0;
  });

  applyFilters(sorted);
}

function filterTable() {
  const search = document.getElementById('tableSearch').value.toLowerCase();
  const region = document.getElementById('regionFilter').value;

  let filtered = [...state.rankings];
  if (search) filtered = filtered.filter(r =>
    r.location.toLowerCase().includes(search) ||
    r.state.toLowerCase().includes(search)
  );
  if (region) filtered = filtered.filter(r => r.region === region);

  applyFilters(filtered);
}

function applyFilters(data) {
  drawTable(data);
}

// ── Export ─────────────────────────────────────────────────────────────────
async function exportExcel() {
  const btn = document.getElementById('exportExcelBtn');
  if (btn) btn.disabled = true;

  try {
    const payload = {
      weights: { ...state.weights },
      constraints: { ...state.constraints },
      scenario: state.scenario,
      data: state.customData || null,
    };

    const res = await fetch('/export-custom', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!res.ok) throw new Error('Export failed');

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'Plant_Location_Optimization_Report.xlsx';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  } catch (err) {
    alert('Export failed: ' + err.message);
  } finally {
    if (btn) btn.disabled = false;
  }
}

function exportPDF() {
  window.print();
}
