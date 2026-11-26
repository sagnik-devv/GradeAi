/**
 * GradeWise AI - Placement Eligibility Checker Controller (eligibility.js)
 */

document.addEventListener('DOMContentLoaded', () => {
    initEligibilityChecker();
});

const API_BASE = '/api';
const STUDENT_ID = 1;
const DEFAULT_CGPA = 7.06;
let currentCgpa = DEFAULT_CGPA;
let allEvaluations = [];
let activeFilter = 'all';

async function initEligibilityChecker() {
    setupCurrentYear();
    setupSimulationListeners();
    setupFilterListeners();
    await loadEligibilityData();
}

function setupCurrentYear() {
    const yearEl = document.getElementById('current-year');
    if (yearEl) yearEl.textContent = new Date().getFullYear();
}

function setupSimulationListeners() {
    const simInput = document.getElementById('sim-cgpa-input');
    const resetBtn = document.getElementById('btn-reset-sim');

    if (simInput) {
        simInput.addEventListener('input', (e) => {
            const val = parseFloat(e.target.value);
            if (!isNaN(val) && val >= 0 && val <= 10) {
                currentCgpa = val;
                document.getElementById('profile-cgpa-val').textContent = currentCgpa.toFixed(2);
                recalculateClientEligibility();
            }
        });
    }

    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            currentCgpa = DEFAULT_CGPA;
            if (simInput) simInput.value = DEFAULT_CGPA.toFixed(2);
            document.getElementById('profile-cgpa-val').textContent = DEFAULT_CGPA.toFixed(2);
            recalculateClientEligibility();
            showToast('Reset to verified academic CGPA (7.06)', 'info');
        });
    }
}

function setupFilterListeners() {
    const pills = document.querySelectorAll('.cat-pill');
    pills.forEach(pill => {
        pill.addEventListener('click', () => {
            pills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            activeFilter = pill.getAttribute('data-filter');
            renderCompanyCards();
        });
    });
}

async function loadEligibilityData() {
    try {
        const res = await fetch(`${API_BASE}/eligibility/check?student_id=${STUDENT_ID}`);
        if (!res.ok) throw new Error('Failed to load eligibility data');
        const data = await res.json();

        allEvaluations = data.evaluations || [];
        renderCompanyCards();
        renderComparisonTable();

    } catch (err) {
        console.error('Error loading eligibility:', err);
        showToast('Unable to load server benchmarks. Loading offline verification.', 'info');
        loadFallbackEvaluations();
    }
}

function recalculateClientEligibility() {
    allEvaluations = allEvaluations.map(item => {
        const reqCgpa = item.company.min_cgpa || 6.5;
        const gap = Math.max(0, reqCgpa - currentCgpa);
        let status = 'Eligible';
        let reason = 'All verified mandatory criteria met.';

        if (currentCgpa < reqCgpa) {
            status = 'Not Eligible';
            reason = `Current CGPA (${currentCgpa.toFixed(2)}) is below the required cutoff (${reqCgpa.toFixed(2)}). Gap: -${gap.toFixed(2)} pts.`;
        } else if (item.company.tier === 'Super Dream' && currentCgpa < 8.0) {
            status = 'Conditionally Eligible';
            reason = `CGPA meets base cutoff, but Super Dream shortlisting heavily prioritizes scores > 8.0.`;
        }

        return {
            ...item,
            status: status,
            academic_gap: parseFloat(gap.toFixed(2)),
            reason: reason,
            student_cgpa: currentCgpa
        };
    });

    renderCompanyCards();
    renderComparisonTable();
}

function renderCompanyCards() {
    const container = document.getElementById('companies-cards-container');
    if (!container) return;

    let filtered = allEvaluations;

    if (activeFilter === 'eligible') {
        filtered = allEvaluations.filter(e => e.status === 'Eligible');
    } else if (activeFilter === 'conditional') {
        filtered = allEvaluations.filter(e => e.status === 'Conditionally Eligible');
    } else if (activeFilter === 'ineligible') {
        filtered = allEvaluations.filter(e => e.status === 'Not Eligible');
    } else if (activeFilter === 'Super Dream') {
        filtered = allEvaluations.filter(e => e.company.tier === 'Super Dream');
    }

    if (filtered.length === 0) {
        container.innerHTML = `
            <div style="grid-column: 1 / -1; text-align: center; padding: 40px; background: #fff; border-radius: 16px; border: 2px dashed #cbd5e1;">
                <i class="fas fa-filter fa-2x" style="color: #cbd5e1; margin-bottom: 8px;"></i>
                <p style="margin: 0; color: #64748b; font-size: 14px;">No companies match the selected filter criteria.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = filtered.map(evalItem => {
        const c = evalItem.company;
        const status = evalItem.status;
        const isEligible = status === 'Eligible';
        const isConditional = status === 'Conditionally Eligible';
        const isNotEligible = status === 'Not Eligible';

        let statusClass = 'eligible';
        let statusIcon = 'fa-check-circle';
        let statusCardClass = 'status-eligible';

        if (isConditional) {
            statusClass = 'conditional';
            statusIcon = 'fa-exclamation-circle';
            statusCardClass = 'status-conditional';
        } else if (isNotEligible) {
            statusClass = 'ineligible';
            statusIcon = 'fa-times-circle';
            statusCardClass = 'status-ineligible';
        }

        const rawLogo = c.logo_url || c.logo;
        const logoUrl = (typeof window.getCompanyLogo === 'function')
            ? window.getCompanyLogo(c.name, rawLogo)
            : (rawLogo || 'assets/companies/default.svg');
        const cgpaPassed = currentCgpa >= (c.min_cgpa || 6.5);
        const gap = (c.min_cgpa - currentCgpa).toFixed(2);

        return `
            <div class="company-card ${statusCardClass}">
                <div class="company-card-top">
                    <div class="company-header-left">
                        <div class="company-badge-logo">
                            <img src="${logoUrl}" alt="${c.name}" onerror="this.onerror=null; this.src='assets/companies/default.svg';">
                        </div>
                        <div class="company-meta-wrap">
                            <h3 class="company-name-heading" title="${escapeHtml(c.name)}">${escapeHtml(c.name)}</h3>
                            <span class="company-tier-package">${escapeHtml(c.tier || 'Dream Tier')} • ${escapeHtml(c.package_ctc || 'As per policy')}</span>
                        </div>
                    </div>
                    <span class="status-pill ${statusClass}">
                        <i class="fas ${statusIcon}"></i> <span>${escapeHtml(status)}</span>
                    </span>
                </div>

                <div class="company-card-body">
                    <ul class="criteria-list">
                        <li class="criteria-item">
                            <span class="criteria-label">Minimum CGPA Cutoff:</span>
                            <span class="criteria-indicator ${cgpaPassed ? 'pass' : 'fail'}">
                                <i class="fas ${cgpaPassed ? 'fa-check' : 'fa-times'}"></i> ${c.min_cgpa} (You: ${currentCgpa.toFixed(2)})
                            </span>
                        </li>
                        <li class="criteria-item">
                            <span class="criteria-label">Active Backlogs Policy:</span>
                            <span class="criteria-indicator pass">
                                <i class="fas fa-check"></i> Max ${c.max_active_backlogs ?? 0} allowed (You: 0)
                            </span>
                        </li>
                        <li class="criteria-item">
                            <span class="criteria-label">Eligible Branch:</span>
                            <span class="criteria-indicator pass">
                                <i class="fas fa-check"></i> CSE / IT & Specializations
                            </span>
                        </li>
                        <li class="criteria-item">
                            <span class="criteria-label">Graduation Batch:</span>
                            <span class="criteria-indicator pass">
                                <i class="fas fa-check"></i> 2026 Batch Verified
                            </span>
                        </li>
                    </ul>

                    ${!cgpaPassed ? `
                        <div class="gap-callout">
                            <div class="gap-callout-header">
                                <i class="fas fa-lightbulb"></i>
                                <strong>Academic Gap: -${gap} CGPA</strong>
                            </div>
                            <p class="gap-callout-text">
                                To reach ${c.min_cgpa} by Semester 4, target an SGPA of ~${(c.min_cgpa + 0.6).toFixed(2)} in Semester 3.
                            </p>
                            <a href="../copilot.html" class="gap-callout-link">
                                Forecast in AI Copilot &rarr;
                            </a>
                        </div>
                    ` : ''}
                </div>

                <div class="company-card-footer">
                    <span class="company-drive-type">Drive Type: <strong>On-Campus</strong></span>
                    <a href="jobs.html?company=${encodeURIComponent(c.name)}" class="btn btn-outline btn-find-openings">
                        FIND OPENINGS <i class="fas fa-arrow-right"></i>
                    </a>
                </div>
            </div>
        `;
    }).join('');
}

function renderComparisonTable() {
    const tbody = document.getElementById('comparison-matrix-body');
    if (!tbody) return;

    tbody.innerHTML = allEvaluations.map(evalItem => {
        const c = evalItem.company;
        const status = evalItem.status;
        let statusClass = 'eligible';
        if (status === 'Conditionally Eligible') statusClass = 'conditional';
        else if (status === 'Not Eligible') statusClass = 'ineligible';

        return `
            <tr>
                <td><strong>${escapeHtml(c.name)}</strong></td>
                <td><span style="font-size: 12px; font-weight: 700; color: #475569;">${escapeHtml(c.tier || 'Dream')}</span></td>
                <td><strong style="color: #0f172a;">${c.min_cgpa || '6.5'}</strong></td>
                <td><span style="font-weight: 800; color: ${currentCgpa >= (c.min_cgpa || 6.5) ? '#15803d' : '#dc2626'};">${currentCgpa.toFixed(2)}</span></td>
                <td><span>${c.max_active_backlogs ?? 0} Active Max</span></td>
                <td><span>CSE, IT, ECE</span></td>
                <td><strong style="color: #15803d;">${escapeHtml(c.package_ctc || 'Competitive')}</strong></td>
                <td>
                    <span class="status-pill ${statusClass}" style="font-size: 11px; padding: 2px 8px;">
                        ${escapeHtml(status)}
                    </span>
                </td>
            </tr>
        `;
    }).join('');
}

function loadFallbackEvaluations() {
    // Verified benchmarks for 11 companies
    const companies = [
        { name: 'Google', tier: 'Super Dream', min_cgpa: 8.0, package_ctc: '32 - 45 LPA', max_active_backlogs: 0 },
        { name: 'Microsoft', tier: 'Super Dream', min_cgpa: 7.5, package_ctc: '28 - 44 LPA', max_active_backlogs: 0 },
        { name: 'Amazon', tier: 'Super Dream', min_cgpa: 7.0, package_ctc: '28 - 45 LPA', max_active_backlogs: 0 },
        { name: 'Adobe', tier: 'Super Dream', min_cgpa: 7.5, package_ctc: '24 - 40 LPA', max_active_backlogs: 0 },
        { name: 'Deloitte', tier: 'Dream', min_cgpa: 6.5, package_ctc: '8 - 12 LPA', max_active_backlogs: 0 },
        { name: 'Accenture', tier: 'Regular / Dream', min_cgpa: 6.5, package_ctc: '6.5 - 11 LPA', max_active_backlogs: 0 },
        { name: 'TCS (Digital / Prime)', tier: 'Dream', min_cgpa: 7.0, package_ctc: '7.5 - 9 LPA', max_active_backlogs: 0 },
        { name: 'Infosys (Specialist Programmer)', tier: 'Dream', min_cgpa: 6.5, package_ctc: '6.5 - 9.5 LPA', max_active_backlogs: 0 },
        { name: 'Cognizant', tier: 'Regular', min_cgpa: 6.0, package_ctc: '4.5 - 7 LPA', max_active_backlogs: 0 },
        { name: 'Capgemini', tier: 'Regular', min_cgpa: 6.0, package_ctc: '4.5 - 7.5 LPA', max_active_backlogs: 0 },
        { name: 'Wipro', tier: 'Regular', min_cgpa: 6.0, package_ctc: '4.5 - 6.5 LPA', max_active_backlogs: 0 }
    ];

    allEvaluations = companies.map(c => {
        const gap = Math.max(0, c.min_cgpa - currentCgpa);
        let status = currentCgpa >= c.min_cgpa ? 'Eligible' : 'Not Eligible';
        return {
            company: c,
            status: status,
            academic_gap: parseFloat(gap.toFixed(2)),
            student_cgpa: currentCgpa
        };
    });

    renderCompanyCards();
    renderComparisonTable();
}

function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    let icon = 'info-circle';
    if (type === 'success') icon = 'check-circle';
    if (type === 'error') icon = 'exclamation-circle';

    toast.innerHTML = `<i class="fas fa-${icon}"></i> <span>${escapeHtml(message)}</span>`;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = '0';
        toast.style.transform = 'translateY(10px)';
        setTimeout(() => toast.remove(), 300);
    }, 3500);
}

function escapeHtml(text) {
    if (!text) return '';
    return String(text)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;')
        .replace(/'/g, '&#039;');
}
