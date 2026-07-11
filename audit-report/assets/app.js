/* Audit Report Dashboard — no telemetry, localStorage for fixed state only */
let auditData = null;
let roadmapData = null;
let modulesData = null;
const FIXED_KEY = 'audit-fixed-findings';

async function init() {
  const [findings, roadmap, modules] = await Promise.all([
    fetch('data/findings.json').then(r => r.json()),
    fetch('data/roadmap.json').then(r => r.json()),
    fetch('data/modules.json').then(r => r.json()),
  ]);
  auditData = findings;
  roadmapData = roadmap;
  modulesData = modules;
  applyTheme(localStorage.getItem('audit-theme') || 'light');
  renderDashboard();
  bindEvents();
  renderMermaid();
}

function applyTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem('audit-theme', theme);
}

function getFixedSet() {
  try { return new Set(JSON.parse(localStorage.getItem(FIXED_KEY) || '[]')); }
  catch { return new Set(); }
}

function toggleFixed(id, checked) {
  const s = getFixedSet();
  checked ? s.add(id) : s.delete(id);
  localStorage.setItem(FIXED_KEY, JSON.stringify([...s]));
}

function filteredFindings() {
  const q = document.getElementById('search').value.toLowerCase();
  const sev = document.getElementById('filter-severity').value;
  const cat = document.getElementById('filter-category').value;
  const conf = document.getElementById('filter-confidence').value;
  const st = document.getElementById('filter-status').value;
  const sort = document.getElementById('sort-by').value;

  let list = auditData.findings.filter(f => {
    if (sev && f.severity !== sev) return false;
    if (cat && f.category !== cat) return false;
    if (conf && f.confidence !== conf) return false;
    if (st && f.status !== st) return false;
    if (q) {
      const hay = [f.id, f.title, f.description, f.location.file, f.category].join(' ').toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  list.sort((a, b) => {
    if (sort === 'priority') return b.priority.score - a.priority.score;
    if (sort === 'severity') {
      const o = { critical: 0, high: 1, medium: 2, low: 3, info: 4 };
      return (o[a.severity] ?? 9) - (o[b.severity] ?? 9);
    }
    return a.id.localeCompare(b.id);
  });
  return list;
}

function renderDashboard() {
  const s = auditData.summary;
  const sc = auditData.scores;
  document.getElementById('scores').innerHTML = `
    <div class="card"><h3>Health</h3><div class="score">${sc.health}<small>weighted composite</small></div></div>
    <div class="card"><h3>Security</h3><div class="score">${sc.security}<small>CI + secrets</small></div></div>
    <div class="card"><h3>Reliability</h3><div class="score">${sc.reliability}<small>link integrity</small></div></div>
    <div class="card"><h3>Maintainability</h3><div class="score">${sc.maintainability}<small>structure + lint</small></div></div>
    <div class="card"><h3>Test maturity</h3><div class="score">${sc.test_maturity}<small>automation</small></div></div>
    <div class="card"><h3>Findings</h3><div class="score">${s.total}<small>C:${s.critical} H:${s.high} M:${s.medium}</small></div></div>
  `;

  document.getElementById('methodology').textContent = Object.entries(sc.methodology)
    .map(([k, v]) => `${k}: ${v}`).join(' | ');

  renderCharts();
  renderHeatmap();
  renderTopRisks();
  renderQuickWins();
  renderFindings();
  renderRoadmap();
  renderValidation();
}

function renderCharts() {
  const bySev = {};
  const byCat = {};
  auditData.findings.forEach(f => {
    bySev[f.severity] = (bySev[f.severity] || 0) + 1;
    byCat[f.category] = (byCat[f.category] || 0) + 1;
  });
  const maxS = Math.max(...Object.values(bySev), 1);
  const maxC = Math.max(...Object.values(byCat), 1);

  document.getElementById('chart-severity').innerHTML = Object.entries(bySev)
    .sort((a, b) => ({ critical: 0, high: 1, medium: 2, low: 3, info: 4 }[a[0]] - { critical: 0, high: 1, medium: 2, low: 3, info: 4 }[b[0]]))
    .map(([k, v]) => `<div class="chart-bar"><span class="label">${k}</span><div class="bar-wrap"><div class="bar" style="width:${(v/maxS)*100}%"></div></div><span>${v}</span></div>`).join('');

  document.getElementById('chart-category').innerHTML = Object.entries(byCat)
    .sort((a, b) => b[1] - a[1])
    .map(([k, v]) => `<div class="chart-bar"><span class="label">${k.replace(/_/g,' ')}</span><div class="bar-wrap"><div class="bar" style="width:${(v/maxC)*100}%"></div></div><span>${v}</span></div>`).join('');
}

function renderHeatmap() {
  const mods = ['README.md', '.github/workflows/release.yml', 'CONTRIBUTING.md', 'images/'];
  const cats = [...new Set(auditData.findings.map(f => f.category))];
  const grid = {};
  auditData.findings.forEach(f => {
    let mod = 'README.md';
    if (f.location.file.includes('workflows')) mod = '.github/workflows/release.yml';
    else if (f.location.file.includes('CONTRIBUTING')) mod = 'CONTRIBUTING.md';
    else if (f.location.file.includes('images')) mod = 'images/';
    const key = mod + '::' + f.category;
    grid[key] = (grid[key] || 0) + (f.priority?.score || 10);
  });
  let html = '<div class="heatmap" style="grid-template-columns: 120px repeat(' + cats.length + ',1fr)">';
  html += '<div></div>' + cats.map(c => `<div><b>${c.slice(0,8)}</b></div>`).join('');
  mods.forEach(m => {
    html += `<div><b>${m.split('/').pop()}</b></div>`;
    cats.forEach(c => {
      const v = grid[m + '::' + c] || 0;
      const bg = v > 150 ? '#cf222e' : v > 80 ? '#bc4c00' : v > 40 ? '#bf8703' : v > 0 ? '#1a7f37' : 'var(--bg)';
      const fg = v > 40 ? '#fff' : 'var(--text)';
      html += `<div class="heatmap-cell" style="background:${bg};color:${fg}">${v || '-'}</div>`;
    });
  });
  html += '</div>';
  document.getElementById('heatmap').innerHTML = html;
}

function renderTopRisks() {
  const top = [...auditData.findings].sort((a, b) => b.priority.score - a.priority.score).slice(0, 10);
  document.getElementById('top-risks').innerHTML = '<ol>' + top.map(f =>
    `<li><strong>${f.id}</strong> ${f.title} <span class="badge ${f.severity}">${f.severity}</span> (${f.priority.score})</li>`
  ).join('') + '</ol>';
}

function renderQuickWins() {
  const ids = roadmapData.quick_wins || [];
  document.getElementById('quick-wins').innerHTML = '<ul>' + ids.map(id => {
    const f = auditData.findings.find(x => x.id === id);
    return f ? `<li><strong>${f.id}</strong> ${f.title} — effort ${f.effort.estimate}</li>` : '';
  }).join('') + '</ul>';
}

function renderFindings() {
  const fixed = getFixedSet();
  const list = filteredFindings();
  document.getElementById('findings-count').textContent = `${list.length} findings`;
  document.getElementById('findings-list').innerHTML = list.map(f => {
    const isFixed = fixed.has(f.id);
    return `
    <div class="finding ${isFixed ? 'fixed' : ''}" data-id="${f.id}">
      <div class="finding-header" onclick="toggleFinding(this.parentElement)">
        <input type="checkbox" class="no-print" ${isFixed ? 'checked' : ''} onclick="event.stopPropagation(); toggleFixed('${f.id}', this.checked); this.closest('.finding').classList.toggle('fixed', this.checked)">
        <strong>${f.id}</strong>
        <span>${f.title}</span>
        <span class="badge ${f.severity}">${f.severity}</span>
        <span class="badge info">${f.status}</span>
        <code>${f.location.file}:${f.location.start_line}</code>
        <span style="margin-left:auto;color:var(--muted)">priority ${f.priority.score}</span>
      </div>
      <div class="finding-body">
        <p><strong>Description:</strong> ${f.description}</p>
        <div class="meta-row">
          <span>Category: ${f.category}</span>
          <span>Confidence: ${f.confidence}</span>
          ${f.cwe ? `<span>CWE: ${f.cwe}</span>` : ''}
          ${f.owasp ? `<span>OWASP: ${f.owasp}</span>` : ''}
        </div>
        <p><strong>Evidence:</strong></p><ul>${(f.evidence||[]).map(e=>`<li>${e}</li>`).join('')}</ul>
        <p><strong>Impact:</strong> ${(f.impact||[]).join('; ')}</p>
        <p><strong>Recommendation:</strong> ${f.recommendation?.immediate_fix || ''} / ${f.recommendation?.long_term_fix || ''}</p>
        ${f.patch_example ? `<p><strong>Patch:</strong></p><pre><code>${escapeHtml(f.patch_example)}</code></pre>` : ''}
        <p><strong>Effort:</strong> ${f.effort.estimate} (~${f.effort.approximate_engineering_days}d)</p>
      </div>
    </div>`;
  }).join('');
}

function renderRoadmap() {
  document.getElementById('roadmap').innerHTML = roadmapData.phases.map(p => `
    <div class="card" style="margin-bottom:1rem">
      <h3>${p.name} (${p.timeline})</h3>
      <p style="color:var(--muted);margin:0 0 .75rem">${p.goal}</p>
      <table style="width:100%;font-size:.8rem;border-collapse:collapse">
        <thead><tr><th>ID</th><th>Task</th><th>Priority</th><th>Effort</th><th>Findings</th></tr></thead>
        <tbody>${p.items.map(i => `<tr>
          <td>${i.id}</td><td>${i.task}</td><td>${i.priority}</td><td>${i.effort}</td>
          <td>${(i.finding_ids||[]).join(', ')}</td></tr>`).join('')}
        </tbody>
      </table>
    </div>`).join('');
}

function renderValidation() {
  fetch('data/commands.json').then(r => r.json()).then(cmd => {
    const v = cmd.validation;
    document.getElementById('validation').innerHTML = Object.entries(v)
      .map(([k, val]) => `<div class="chart-bar"><span class="label">${k}</span><span>${val}</span></div>`).join('');
  });
}

function toggleFinding(el) { el.classList.toggle('open'); }

function escapeHtml(s) {
  return s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
}

function bindEvents() {
  ['search','filter-severity','filter-category','filter-confidence','filter-status','sort-by'].forEach(id => {
    document.getElementById(id).addEventListener('input', renderFindings);
    document.getElementById(id).addEventListener('change', renderFindings);
  });
  document.getElementById('theme-toggle').addEventListener('click', () => {
    const cur = document.documentElement.getAttribute('data-theme');
    applyTheme(cur === 'dark' ? 'light' : 'dark');
  });
  document.getElementById('export-json').addEventListener('click', () => exportData('json'));
  document.getElementById('export-csv').addEventListener('click', () => exportData('csv'));
  document.getElementById('print-btn').addEventListener('click', () => window.print());
}

function exportData(fmt) {
  const list = filteredFindings();
  if (fmt === 'json') {
    download('findings-export.json', JSON.stringify(list, null, 2));
  } else {
    const cols = ['id','title','severity','category','status','confidence','file','line','priority'];
    const rows = [cols.join(',')].concat(list.map(f =>
      [f.id, f.title, f.severity, f.category, f.status, f.confidence,
       f.location.file, f.location.start_line, f.priority.score]
        .map(v => `"${String(v).replace(/"/g,'""')}"`).join(',')
    ));
    download('findings-export.csv', rows.join('\n'));
  }
}

function download(name, content) {
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([content], { type: 'text/plain' }));
  a.download = name;
  a.click();
}

async function renderMermaid() {
  if (!window.mermaid) return;
  mermaid.initialize({ startOnLoad: false, theme: document.documentElement.getAttribute('data-theme') === 'dark' ? 'dark' : 'default' });
  const diagrams = [
    ['diagram-system', 'diagrams/system-context.mmd'],
    ['diagram-containers', 'diagrams/containers.mmd'],
    ['diagram-cicd', 'diagrams/ci-cd.mmd'],
    ['diagram-trust', 'diagrams/trust-boundaries.mmd'],
  ];
  for (const [elId, path] of diagrams) {
    const el = document.getElementById(elId);
    if (!el) continue;
    try {
      const text = await fetch(path).then(r => r.text());
      const { svg } = await mermaid.render(elId + '-svg', text);
      el.innerHTML = svg;
    } catch (e) {
      el.textContent = 'Diagram load error: ' + e.message;
    }
  }
}

document.addEventListener('DOMContentLoaded', init);
