/**
 * GradeWise AI - Application Pipeline Tracker Controller (applications.js)
 */

document.addEventListener('DOMContentLoaded', () => {
    initApplicationTracker();
});

const API_BASE = '/api';
const STUDENT_ID = 1;
let applications = [];
let searchQuery = '';

const ALL_STATUSES = [
    'Saved',
    'Applied',
    'Assessment Pending',
    'Assessment Completed',
    'Interview Scheduled',
    'Shortlisted',
    'Offer Received',
    'Selected',
    'Rejected'
];

async function initApplicationTracker() {
    setupCurrentYear();
    setupViewToggles();
    setupModalHandlers();
    setupSearchListener();
    await loadApplicationsData();
}

function setupCurrentYear() {
    const yearEl = document.getElementById('current-year');
    if (yearEl) yearEl.textContent = new Date().getFullYear();
}

function setupViewToggles() {
    const btnKanban = document.getElementById('btn-view-kanban');
    const btnList = document.getElementById('btn-view-list');
    const kanbanView = document.getElementById('pipeline-kanban-view');
    const listView = document.getElementById('pipeline-list-view');

    if (btnKanban && btnList) {
        btnKanban.addEventListener('click', () => {
            btnKanban.classList.add('active');
            btnList.classList.remove('active');
            if (kanbanView) kanbanView.style.display = 'flex';
            if (listView) listView.style.display = 'none';
        });

        btnList.addEventListener('click', () => {
            btnList.classList.add('active');
            btnKanban.classList.remove('active');
            if (kanbanView) kanbanView.style.display = 'none';
            if (listView) listView.style.display = 'block';
        });
    }
}

function setupSearchListener() {
    const searchInput = document.getElementById('app-search-input');
    if (searchInput) {
        searchInput.addEventListener('input', (e) => {
            searchQuery = e.target.value.toLowerCase().trim();
            renderKanbanBoard();
            renderTableView();
        });
    }
}

function setupModalHandlers() {
    const modal = document.getElementById('add-application-modal');
    const openBtn = document.getElementById('btn-open-add-modal');
    const closeBtn = document.getElementById('btn-close-modal');
    const cancelBtn = document.getElementById('btn-cancel-modal');
    const form = document.getElementById('add-app-form');

    const openModal = () => { if (modal) modal.style.display = 'flex'; };
    const closeModal = () => {
        if (modal) modal.style.display = 'none';
        if (form) form.reset();
    };

    if (openBtn) openBtn.addEventListener('click', openModal);
    if (closeBtn) closeBtn.addEventListener('click', closeModal);
    if (cancelBtn) cancelBtn.addEventListener('click', closeModal);

    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) closeModal();
        });
    }

    if (form) {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            await submitNewApplication();
            closeModal();
        });
    }
}

async function loadApplicationsData() {
    try {
        const res = await fetch(`${API_BASE}/applications?student_id=${STUDENT_ID}`);
        if (!res.ok) throw new Error('Failed to load applications');
        const data = await res.json();
        applications = data.applications || [];

        renderKanbanBoard();
        renderTableView();
        await loadAnalytics();

    } catch (err) {
        console.error('Error fetching applications:', err);
        showToast('Unable to load application records from server', 'error');
    }
}

async function loadAnalytics() {
    try {
        const res = await fetch(`${API_BASE}/applications/analytics?student_id=${STUDENT_ID}`);
        if (res.ok) {
            const data = await res.json();
            const analytics = data.analytics || {};

            const totalEl = document.getElementById('stat-total-apps');
            if (totalEl) totalEl.textContent = analytics.total_tracked || applications.length;

            const testsEl = document.getElementById('stat-tests-pending');
            if (testsEl) testsEl.textContent = (analytics.by_status && analytics.by_status['Assessment Pending']) || 0;

            const interviewsEl = document.getElementById('stat-interviews');
            if (interviewsEl) interviewsEl.textContent = (analytics.by_status && analytics.by_status['Interview Scheduled']) || 0;

            const offersEl = document.getElementById('stat-offers');
            if (offersEl) {
                const offers = (analytics.by_status && analytics.by_status['Offer Received']) || 0;
                const selected = (analytics.by_status && analytics.by_status['Selected']) || 0;
                offersEl.textContent = offers + selected;
            }
        }
    } catch (e) {
        console.error(e);
    }
}

function getFilteredApplications() {
    if (!searchQuery) return applications;
    return applications.filter(app => 
        (app.company_name || '').toLowerCase().includes(searchQuery) ||
        (app.job_title || '').toLowerCase().includes(searchQuery) ||
        (app.notes || '').toLowerCase().includes(searchQuery)
    );
}

function renderKanbanBoard() {
    const filtered = getFilteredApplications();

    ALL_STATUSES.forEach(status => {
        const colId = `col-${status.replace(/\s+/g, '-')}`;
        const countId = `count-${status.replace(/\s+/g, '-')}`;
        const colList = document.getElementById(colId);
        const countBadge = document.getElementById(countId);

        if (!colList) return;

        const appsInCol = filtered.filter(a => a.status === status);
        if (countBadge) countBadge.textContent = appsInCol.length;

        if (appsInCol.length === 0) {
            colList.innerHTML = `<div style="text-align: center; padding: 24px 8px; color: #94a3b8; font-size: 12px; font-style: italic;">No items</div>`;
            return;
        }

        colList.innerHTML = appsInCol.map(app => {
            const logoUrl = (typeof window.getCompanyLogo === 'function')
                ? window.getCompanyLogo(app.company_name)
                : 'assets/companies/default.svg';

            return `
            <div class="kanban-card" id="app-card-${app.id}">
                <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                    <img src="${logoUrl}" alt="${escapeHtml(app.company_name)}" style="width: 20px; height: 20px; object-fit: contain; border-radius: 4px; background: #fff;" onerror="this.onerror=null; this.src='assets/companies/default.svg';">
                    <span class="company-sub" style="margin: 0;">${escapeHtml(app.company_name)}</span>
                </div>
                <h4>${escapeHtml(app.job_title)}</h4>
                
                <div class="kanban-card-meta">
                    ${app.location ? `<span><i class="fas fa-map-marker-alt"></i> ${escapeHtml(app.location)}</span>` : ''}
                    ${app.salary_offered ? `<span><i class="fas fa-money-bill-wave" style="color: #15803d;"></i> ${escapeHtml(app.salary_offered)}</span>` : ''}
                    ${app.interview_date ? `<span style="color: #7e22ce; font-weight: 700;"><i class="fas fa-calendar-check"></i> ${escapeHtml(app.interview_date.replace('T', ' '))}</span>` : ''}
                    ${app.application_deadline ? `<span><i class="far fa-clock"></i> Due: ${escapeHtml(app.application_deadline)}</span>` : ''}
                </div>

                ${app.notes ? `<div style="margin-top: 6px; font-size: 11px; color: #475569; background: #f8fafc; padding: 4px 6px; border-radius: 6px; font-style: italic;">"${escapeHtml(app.notes)}"</div>` : ''}

                <div class="kanban-card-footer">
                    <select class="status-change-select" onchange="updateApplicationStatus(${app.id}, this.value)">
                        ${ALL_STATUSES.map(s => `<option value="${s}" ${s === app.status ? 'selected' : ''}>${s}</option>`).join('')}
                    </select>

                    <button onclick="deleteApplicationItem(${app.id})" style="background: none; border: none; color: #94a3b8; cursor: pointer; font-size: 12px;" title="Delete Application">
                        <i class="fas fa-trash-alt"></i>
                    </button>
                </div>
            </div>
        `).join('');
    });
}

function renderTableView() {
    const tbody = document.getElementById('applications-table-body');
    if (!tbody) return;

    const filtered = getFilteredApplications();

    if (filtered.length === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="8" style="text-align: center; padding: 24px; color: #94a3b8;">
                    No tracked job applications match your query.
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = filtered.map(app => `
        <tr>
            <td><strong>${escapeHtml(app.company_name)}</strong></td>
            <td>${escapeHtml(app.job_title)}</td>
            <td>
                <select class="status-change-select" onchange="updateApplicationStatus(${app.id}, this.value)">
                    ${ALL_STATUSES.map(s => `<option value="${s}" ${s === app.status ? 'selected' : ''}>${s}</option>`).join('')}
                </select>
            </td>
            <td><span style="font-size: 12px; color: #64748b;">${app.applied_date ? app.applied_date.substring(0, 10) : 'Recent'}</span></td>
            <td><span style="font-size: 12px; font-weight: 700; color: #7e22ce;">${app.interview_date ? app.interview_date.replace('T', ' ') : '—'}</span></td>
            <td><strong style="color: #15803d; font-size: 12.5px;">${escapeHtml(app.salary_offered || 'As per policy')}</strong></td>
            <td><span style="font-size: 12px; color: #475569;">${escapeHtml(app.notes || '—')}</span></td>
            <td>
                <button onclick="deleteApplicationItem(${app.id})" class="btn btn-outline" style="font-size: 11px; padding: 4px 8px; color: #ef4444; border-color: #fca5a5;">
                    <i class="fas fa-trash"></i>
                </button>
            </td>
        </tr>
    `).join('');
}

async function updateApplicationStatus(appId, newStatus) {
    try {
        const res = await fetch(`${API_BASE}/applications/${appId}/status`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: newStatus })
        });

        if (res.ok) {
            showToast(`Status updated to "${newStatus}"`, 'success');
            // update in-memory
            const item = applications.find(a => a.id === appId);
            if (item) item.status = newStatus;
            renderKanbanBoard();
            renderTableView();
            await loadAnalytics();
        } else {
            showToast('Failed to update application status', 'error');
        }
    } catch (err) {
        console.error(err);
        showToast('Error updating status', 'error');
    }
}

async function deleteApplicationItem(appId) {
    if (!confirm('Are you sure you want to remove this application from your tracker?')) return;

    try {
        const res = await fetch(`${API_BASE}/applications/${appId}`, {
            method: 'DELETE'
        });

        if (res.ok) {
            showToast('Application removed from tracker', 'info');
            applications = applications.filter(a => a.id !== appId);
            renderKanbanBoard();
            renderTableView();
            await loadAnalytics();
        } else {
            showToast('Failed to delete application', 'error');
        }
    } catch (err) {
        console.error(err);
        showToast('Error deleting application', 'error');
    }
}

async function submitNewApplication() {
    const payload = {
        student_id: STUDENT_ID,
        company_name: document.getElementById('m-company').value.trim(),
        job_title: document.getElementById('m-role').value.trim(),
        status: document.getElementById('m-status').value,
        location: document.getElementById('m-location').value.trim(),
        salary_offered: document.getElementById('m-salary').value.trim(),
        application_deadline: document.getElementById('m-deadline').value || null,
        interview_date: document.getElementById('m-interview-date').value || null,
        job_url: document.getElementById('m-url').value.trim() || null,
        notes: document.getElementById('m-notes').value.trim()
    };

    try {
        const res = await fetch(`${API_BASE}/applications/create`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(payload)
        });

        const data = await res.json();
        if (res.ok) {
            showToast('Application added to pipeline!', 'success');
            await loadApplicationsData();
        } else {
            showToast(data.error || 'Failed to add application', 'error');
        }
    } catch (err) {
        console.error(err);
        showToast('Error saving application', 'error');
    }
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
