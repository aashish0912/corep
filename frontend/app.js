/**
 * COREP Reporting Assistant - Frontend Application
 */
const API_BASE = window.location.origin;

// State
let currentAuditTrail = [];
let compositionChart = null, ratiosChart = null;

// DOM Elements
const queryForm = document.getElementById('queryForm');
const submitBtn = document.getElementById('submitBtn');
const exportBtn = document.getElementById('exportBtn');
const questionInput = document.getElementById('question');
const scenarioInput = document.getElementById('scenario');
const rwaInput = document.getElementById('rwa');
const templateContent = document.getElementById('templateContent');
const templateMeta = document.getElementById('templateMeta');
const auditContainer = document.getElementById('auditContainer');
const validationPanel = document.getElementById('validationPanel');
const validationSummary = document.getElementById('validationSummary');
const validationList = document.getElementById('validationList');
const summarySection = document.getElementById('summarySection');
const summaryText = document.getElementById('summaryText');
const warningsSection = document.getElementById('warningsSection');
const warningsList = document.getElementById('warningsList');
const scenariosList = document.getElementById('scenariosList');
const chartsSection = document.getElementById('chartsSection');
const emptyState = document.getElementById('emptyState');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    document.documentElement.setAttribute('data-theme', localStorage.getItem('theme') || 'light');
    loadSampleScenarios();
    queryForm.addEventListener('submit', handleFormSubmit);
    document.getElementById('themeToggle').addEventListener('click', () => {
        const newTheme = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('theme', newTheme);
    });
    exportBtn.addEventListener('click', () => window.print());
});

// Load Sample Scenarios from API
async function loadSampleScenarios() {
    try {
        const data = await (await fetch(`${API_BASE}/api/sample-scenarios`)).json();
        scenariosList.innerHTML = data.scenarios.map(s =>
            `<div class="scenario-item" data-question="${escapeHtml(s.question)}" data-scenario="${escapeHtml(s.scenario)}">${escapeHtml(s.title)}</div>`
        ).join('');
        document.querySelectorAll('.scenario-item').forEach(item => {
            item.addEventListener('click', () => {
                questionInput.value = item.dataset.question;
                scenarioInput.value = item.dataset.scenario;
            });
        });
    } catch (e) { console.error('Failed to load scenarios:', e); }
}

// Form Submission Handler
async function handleFormSubmit(e) {
    e.preventDefault();
    const question = questionInput.value.trim(), scenario = scenarioInput.value.trim();
    const rwa = rwaInput.value ? parseFloat(rwaInput.value) : null;

    if (!question || !scenario) return alert('Please enter both question and scenario.');

    submitBtn.disabled = true;
    submitBtn.classList.add('loading');

    try {
        const response = await fetch(`${API_BASE}/api/query`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ question, scenario, rwa })
        });
        if (!response.ok) throw new Error((await response.json()).detail || 'Request failed');
        updateUI(await response.json(), rwa);
    } catch (error) {
        templateContent.innerHTML = `<div class="empty-state"><h3>Error</h3><p>${escapeHtml(error.message)}</p></div>`;
    } finally {
        submitBtn.disabled = false;
        submitBtn.classList.remove('loading');
    }
}

// Update UI with response data
function updateUI(data, rwa) {
    currentAuditTrail = data.audit_trail || [];
    templateMeta.textContent = `${data.template_id} - ${data.template_name}`;
    emptyState.style.display = 'none';
    chartsSection.style.display = 'grid';

    // Extract values and render charts
    const values = {};
    data.sections.forEach(s => s.rows.forEach(r => { if (r.has_value) values[r.row_id] = r.value; }));
    renderCharts(values, rwa);
    renderTemplate(data.sections);
    renderAuditTrail(data.audit_trail);
    renderValidation(data.validation);

    // Summary and Warnings
    summarySection.style.display = data.summary ? 'block' : 'none';
    summaryText.textContent = data.summary || '';
    warningsSection.style.display = data.warnings?.length ? 'block' : 'none';
    warningsList.innerHTML = (data.warnings || []).map(w => `<li>${escapeHtml(w)}</li>`).join('');
}

// Render Charts using Chart.js
function renderCharts(values, rwa) {
    const cet1 = values['510'] || 0, at1 = values['530'] || 0, t2 = values['750'] || 0;

    // Capital Composition Donut Chart
    if (compositionChart) compositionChart.destroy();
    compositionChart = new Chart(document.getElementById('compositionChart').getContext('2d'), {
        type: 'doughnut',
        data: {
            labels: ['CET1', 'AT1', 'Tier 2'],
            datasets: [{ data: [cet1, at1, t2], backgroundColor: ['#10b981', '#3b82f6', '#6366f1'], borderWidth: 0 }]
        },
        options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'right' } } }
    });

    // Capital Ratios Bar Chart
    if (ratiosChart) ratiosChart.destroy();
    const ctx = document.getElementById('ratiosChart').getContext('2d');
    if (rwa && rwa > 0) {
        ratiosChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: ['CET1 %', 'Tier 1 %', 'Total %'],
                datasets: [
                    { label: 'Actual', data: [(cet1 / rwa) * 100, ((cet1 + at1) / rwa) * 100, ((cet1 + at1 + t2) / rwa) * 100], backgroundColor: '#3b82f6' },
                    { label: 'Minimum', data: [4.5, 6.0, 8.0], type: 'line', borderColor: '#ef4444', borderWidth: 2 }
                ]
            },
            options: { responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } }
        });
    } else {
        ctx.font = "14px Inter";
        ctx.fillText("Enter RWA to see ratios", 20, 100);
    }
}

// Render Template Table
function renderTemplate(sections) {
    templateContent.innerHTML = sections.map(section => `
        <div class="template-section fade-in">
            <h4>${escapeHtml(section.name)}</h4>
            <table class="template-table">
                <thead><tr><th>Row</th><th>Description</th><th>Value (£M)</th></tr></thead>
                <tbody>${section.rows.map(row => `
                    <tr class="${row.is_calculated ? 'row-calculated' : ''} ${['200', '510', '530', '710', '750', '880'].includes(row.row_id) ? 'row-total' : ''}" data-row-id="${row.row_id}">
                        <td class="row-id">${row.row_id}</td>
                        <td>${escapeHtml(row.label)}${row.is_calculated ? '<span class="calc-badge">Calc</span>' : ''}</td>
                        <td class="row-value ${row.has_value ? 'has-value' : 'no-value'}">${row.has_value ? formatCurrency(row.value) : '—'}</td>
                    </tr>
                `).join('')}</tbody>
            </table>
        </div>
    `).join('');
}

// Render Audit Trail
function renderAuditTrail(auditTrail) {
    auditContainer.innerHTML = auditTrail?.length ? auditTrail.map(e => `
        <div class="audit-entry" data-row-id="${e.row_id}">
            <div class="audit-entry-header">
                <span class="audit-row-id">Row ${e.row_id}</span>
                <span class="audit-regulation">${escapeHtml(e.regulation || '')}</span>
            </div>
            <p class="audit-justification">${escapeHtml(e.justification || '')}</p>
        </div>
    `).join('') : '<div class="empty-state small"><p>No audit entries</p></div>';
}

// Render Validation Results
function renderValidation(v) {
    if (!v) { validationPanel.style.display = 'none'; return; }
    validationPanel.style.display = 'block';
    validationSummary.innerHTML = `<span class="validation-count error"><strong>${v.error_count}</strong> Errors</span>
        <span class="validation-count warning"><strong>${v.warning_count}</strong> Warnings</span>`;
    validationList.innerHTML = v.results?.length ? v.results.map(r => `
        <div class="validation-item ${r.severity.toLowerCase()}">${escapeHtml(r.message)}</div>
    `).join('') : '<div class="validation-item info">All checks passed</div>';
}

// Utility Functions
function formatCurrency(v) { return new Intl.NumberFormat('en-GB').format(v); }
function escapeHtml(t) { const d = document.createElement('div'); d.textContent = t || ''; return d.innerHTML; }
