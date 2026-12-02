/**
 * GradeWise AI - Job & Internship Finder Controller (jobs.js)
 */

document.addEventListener('DOMContentLoaded', () => {
    initJobFinder();
});

const API_BASE = '/api';
const STUDENT_ID = 1;
let STUDENT_CGPA = 0.0;

let currentFilter = {
    query: '',
    category: 'all',
    job_types: ['Full-time', 'Internship'],
    work_modes: ['Remote', 'Hybrid', 'On-site'],
    feed_sources: ['jooble'],
    location: '',
    experience: '',
    eligible_only: false,
    verified_only: false,
    sort: 'recent',
    page: 1,
    saved_only: false
};

let allSavedJobIds = new Set();

async function initJobFinder() {
    setupCurrentYear();
    setupEventListeners();
    try {
        const cgpaRes = await fetch(`${API_BASE}/academic/cgpa`);
        if (cgpaRes.ok) {
            const cgpaData = await cgpaRes.json();
            STUDENT_CGPA = parseFloat(cgpaData.current_cgpa || 0.0) || 0.0;
        }
    } catch (e) {
        console.warn('Unable to load student CGPA:', e);
    }
    await fetchSavedJobIds();
    await fetchAndRenderJobs();
    // Background fetch of initial live Jooble jobs
    syncJoobleJobs(false, 'Software Engineer');
}

function setupCurrentYear() {
    const yearEl = document.getElementById('current-year');
    if (yearEl) yearEl.textContent = new Date().getFullYear();
}

function setupEventListeners() {
    // 1. Category Pills
    const catPills = document.querySelectorAll('.cat-pill');
    catPills.forEach(pill => {
        pill.addEventListener('click', () => {
            catPills.forEach(p => p.classList.remove('active'));
            pill.classList.add('active');
            currentFilter.category = pill.getAttribute('data-category');
            currentFilter.page = 1;
            fetchAndRenderJobs();
            if (currentFilter.category && currentFilter.category !== 'all') {
                syncJoobleJobs(false, null, currentFilter.category);
            }
        });
    });

    // 2. Search Bar
    const searchInput = document.getElementById('job-search-input');
    const searchBtn = document.getElementById('btn-job-search');
    const syncLiveBtn = document.getElementById('btn-sync-live-jobs');
    
    if (searchBtn && searchInput) {
        searchBtn.addEventListener('click', () => {
            currentFilter.query = searchInput.value.trim();
            currentFilter.page = 1;
            fetchAndRenderJobs();
            if (currentFilter.query) {
                syncJoobleJobs(false, currentFilter.query);
            }
        });
        searchInput.addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                currentFilter.query = searchInput.value.trim();
                currentFilter.page = 1;
                fetchAndRenderJobs();
                if (currentFilter.query) {
                    syncJoobleJobs(false, currentFilter.query);
                }
            }
        });
    }

    if (syncLiveBtn) {
        syncLiveBtn.addEventListener('click', async () => {
            await syncJoobleJobs(true);
        });
    }

    // 3. Filters
    document.querySelectorAll('.filter-feed-source').forEach(cb => {
        cb.addEventListener('change', () => {
            const checked = Array.from(document.querySelectorAll('.filter-feed-source:checked')).map(c => c.value);
            currentFilter.feed_sources = checked;
            currentFilter.page = 1;
            fetchAndRenderJobs();
        });
    });

    document.querySelectorAll('.filter-type').forEach(cb => {
        cb.addEventListener('change', () => {
            const checked = Array.from(document.querySelectorAll('.filter-type:checked')).map(c => c.value);
            currentFilter.job_types = checked;
            currentFilter.page = 1;
            fetchAndRenderJobs();
        });
    });

    document.querySelectorAll('.filter-mode').forEach(cb => {
        cb.addEventListener('change', () => {
            const checked = Array.from(document.querySelectorAll('.filter-mode:checked')).map(c => c.value);
            currentFilter.work_modes = checked;
            currentFilter.page = 1;
            fetchAndRenderJobs();
        });
    });

    const locationSelect = document.getElementById('filter-location-select');
    if (locationSelect) {
        locationSelect.addEventListener('change', () => {
            currentFilter.location = locationSelect.value;
            currentFilter.page = 1;
            fetchAndRenderJobs();
        });
    }

    document.querySelectorAll('input[name="filter-experience"]').forEach(radio => {
        radio.addEventListener('change', (e) => {
            currentFilter.experience = e.target.value;
            currentFilter.page = 1;
            fetchAndRenderJobs();
        });
    });

    const eligibleOnlyCb = document.getElementById('filter-eligible-only');
    if (eligibleOnlyCb) {
        eligibleOnlyCb.addEventListener('change', (e) => {
            currentFilter.eligible_only = e.target.checked;
            currentFilter.page = 1;
            fetchAndRenderJobs();
        });
    }

    const verifiedOnlyCb = document.getElementById('filter-verified-only');
    if (verifiedOnlyCb) {
        verifiedOnlyCb.addEventListener('change', (e) => {
            currentFilter.verified_only = e.target.checked;
            currentFilter.page = 1;
            fetchAndRenderJobs();
        });
    }

    const sortSelect = document.getElementById('sort-select');
    if (sortSelect) {
        sortSelect.addEventListener('change', (e) => {
            currentFilter.sort = e.target.value;
            fetchAndRenderJobs();
        });
    }

    // Reset Filters
    const resetBtn = document.getElementById('btn-clear-filters');
    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            currentFilter = {
                query: '',
                category: 'all',
                job_types: ['Full-time', 'Internship'],
                work_modes: ['Remote', 'Hybrid', 'On-site'],
                location: '',
                experience: '',
                eligible_only: false,
                verified_only: false,
                sort: 'recent',
                page: 1,
                saved_only: false
            };
            if (searchInput) searchInput.value = '';
            catPills.forEach(p => p.classList.remove('active'));
            if (catPills[0]) catPills[0].classList.add('active');
            document.querySelectorAll('.filter-type').forEach(c => c.checked = true);
            document.querySelectorAll('.filter-mode').forEach(c => c.checked = true);
            if (locationSelect) locationSelect.value = '';
            if (eligibleOnlyCb) eligibleOnlyCb.checked = false;
            if (verifiedOnlyCb) verifiedOnlyCb.checked = false;
            fetchAndRenderJobs();
        });
    }

    // Saved Jobs Button
    const savedJobsBtn = document.getElementById('btn-show-saved-jobs');
    if (savedJobsBtn) {
        savedJobsBtn.addEventListener('click', () => {
            currentFilter.saved_only = !currentFilter.saved_only;
            if (currentFilter.saved_only) {
                savedJobsBtn.classList.remove('btn-outline');
                savedJobsBtn.classList.add('btn-primary');
                showToast('Displaying bookmarked jobs only', 'info');
            } else {
                savedJobsBtn.classList.add('btn-outline');
                savedJobsBtn.classList.remove('btn-primary');
            }
            fetchAndRenderJobs();
        });
    }
}

async function fetchSavedJobIds() {
    try {
        const res = await fetch(`${API_BASE}/jobs/saved`);
        if (res.ok) {
            const data = await res.json();
            const savedJobs = data.saved_jobs || [];
            allSavedJobIds = new Set(savedJobs.map(j => j.id));
            const counter = document.getElementById('saved-jobs-counter');
            if (counter) counter.textContent = allSavedJobIds.size;
        }
    } catch (e) {
        console.error('Error fetching saved job IDs:', e);
    }
}

async function fetchAndRenderJobs() {
    const container = document.getElementById('jobs-container');
    const countText = document.getElementById('jobs-count-text');

    if (!container) return;

    container.innerHTML = `
        <div style="text-align: center; padding: 40px; color: var(--color-silver);">
            <i class="fas fa-spinner fa-spin fa-2x"></i>
            <p style="margin-top: 12px;">Filtering verified job openings...</p>
        </div>
    `;

    try {
        const queryParams = new URLSearchParams({
            category: currentFilter.category,
            query: currentFilter.query,
            location: currentFilter.location,
            page: currentFilter.page,
            limit: 20
        });

        const res = await fetch(`${API_BASE}/jobs?${queryParams.toString()}`);
        if (res.status === 401) {
            window.location.href = '/login.html';
            return;
        }
        if (!res.ok) throw new Error('Failed to fetch jobs');
        const data = await res.json();

        let jobs = data.jobs || [];

        // Enforce strictly real Jooble jobs - no dummy records
        jobs = jobs.filter(j => (j.job_id && String(j.job_id).startsWith('JOOBLE-')));

        if (currentFilter.saved_only) {
            jobs = jobs.filter(j => allSavedJobIds.has(j.id));
        }

        if (currentFilter.job_types.length > 0) {
            jobs = jobs.filter(j => {
                const jt = j.job_type || j.employment_type || 'Full-time';
                return currentFilter.job_types.includes(jt);
            });
        }

        if (currentFilter.work_modes.length > 0) {
            jobs = jobs.filter(j => {
                const wm = j.work_mode || 'On-site';
                return currentFilter.work_modes.includes(wm);
            });
        }

        if (currentFilter.experience === 'Freshers') {
            jobs = jobs.filter(j => (j.experience_level || '').toLowerCase().includes('fresh') || (j.experience_level || '').includes('0'));
        } else if (currentFilter.experience === 'Experienced') {
            jobs = jobs.filter(j => !(j.experience_level || '').toLowerCase().includes('fresh'));
        }

        if (currentFilter.eligible_only) {
            jobs = jobs.filter(j => !j.min_cgpa || STUDENT_CGPA >= j.min_cgpa);
        }

        if (currentFilter.verified_only) {
            jobs = jobs.filter(j => j.is_verified);
        }

        // Sorting
        if (currentFilter.sort === 'deadline') {
            jobs.sort((a, b) => new Date(a.application_deadline || '2099-12-31') - new Date(b.application_deadline || '2099-12-31'));
        }

        if (countText) countText.textContent = jobs.length;

        renderJobListings(jobs);
    } catch (err) {
        console.error('Error fetching jobs:', err);
        container.innerHTML = `
            <div style="text-align: center; padding: 30px; color: #dc2626;">
                <i class="fas fa-exclamation-triangle fa-2x"></i>
                <p style="margin-top: 10px;">Failed to load job listings. Please try again later.</p>
            </div>
        `;
    }
}

function renderJobListings(jobs) {
    const container = document.getElementById('jobs-container');
    if (!container) return;

    if (jobs.length === 0) {
        container.innerHTML = `
            <div style="text-align: center; padding: 48px; background: #fff; border-radius: 16px; border: 2px dashed #cbd5e1;">
                <i class="fas fa-search fa-3x" style="color: #cbd5e1; margin-bottom: 12px;"></i>
                <h3 style="margin: 0 0 6px; font-size: 18px; color: #334155;">No matching opportunities found</h3>
                <p style="margin: 0; color: #64748b; font-size: 14px;">Try clearing some filters or searching for alternative tech roles.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = jobs.map(job => {
        const isSaved = allSavedJobIds.has(job.id);
        const minCgpa = job.min_cgpa || 6.5;
        const isEligible = STUDENT_CGPA >= minCgpa;
        const gap = (minCgpa - STUDENT_CGPA).toFixed(2);

        const skills = (job.skills || []).slice(0, 5);
        const logoUrl = (typeof window.getCompanyLogo === 'function')
            ? window.getCompanyLogo(job.company, job.company_logo)
            : (job.company_logo || 'assets/companies/default.svg');
        const isJooble = (job.job_id && String(job.job_id).startsWith('JOOBLE-'));
        const sourceBadge = isJooble
            ? '<span class="job-verified-pill" style="background:#e0f2fe; color:#0369a1; border:1px solid #bae6fd;"><i class="fas fa-satellite-dish"></i> Jooble Live</span>'
            : (job.is_verified ? '<span class="job-verified-pill"><i class="fas fa-check-circle"></i> Campus Drive</span>' : '');

        return `
            <div class="job-card" id="job-card-${job.id}">
                <div class="job-card-header">
                    <div class="company-logo-badge">
                        <img src="${logoUrl}" alt="${job.company}" onerror="this.onerror=null; this.src='assets/companies/default.svg';">
                    </div>
                    <div class="job-card-title-area">
                        <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px;">
                            <span class="job-company-name">
                                ${escapeHtml(job.company)}
                                ${sourceBadge}
                            </span>
                            <button class="btn-bookmark ${isSaved ? 'saved' : ''}" onclick="toggleSaveJob(${job.id}, this)" title="${isSaved ? 'Remove Bookmark' : 'Save Job'}">
                                <i class="${isSaved ? 'fas' : 'far'} fa-bookmark"></i>
                            </button>
                        </div>
                        <h3 style="margin: 4px 0 6px;">${escapeHtml(job.title)}</h3>
                        <div class="job-meta-strip">
                            <span><i class="fas fa-map-marker-alt"></i> ${escapeHtml(job.location)}</span>
                            <span><i class="fas fa-laptop-house"></i> ${escapeHtml(job.work_mode)}</span>
                            <span><i class="fas fa-briefcase"></i> ${escapeHtml(job.job_type)}</span>
                            ${job.salary_range ? `<span style="font-weight: 800; color: #15803d;"><i class="fas fa-money-bill-wave"></i> ${escapeHtml(job.salary_range)}</span>` : ''}
                        </div>
                    </div>
                </div>

                <div class="job-skills-strip">
                    ${skills.map(s => `<span class="skill-tag">${escapeHtml(s)}</span>`).join('')}
                </div>

                <div class="job-card-footer">
                    <div class="job-eligibility-summary ${isEligible ? 'eligible' : 'ineligible'}">
                        <i class="fas ${isEligible ? 'fa-check-circle' : 'fa-exclamation-circle'}"></i>
                        ${isEligible 
                            ? `<span>Eligible (Requires ${minCgpa} CGPA • You have ${STUDENT_CGPA})</span>` 
                            : `<span>Requires ${minCgpa} CGPA (Gap -${gap} pts)</span>`}
                    </div>

                    <div class="job-card-actions">
                        <a href="job-details.html?id=${job.id}" class="btn btn-outline" style="font-size: 13px; padding: 8px 14px;">
                            <i class="fas fa-info-circle"></i> View Details
                        </a>
                        <a href="${job.apply_url || '#'}" target="_blank" rel="noopener noreferrer" class="btn btn-primary" style="font-size: 13px; padding: 8px 16px;">
                            Apply <i class="fas fa-external-link-alt"></i>
                        </a>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

async function toggleSaveJob(jobId, btn) {
    try {
        const res = await fetch(`${API_BASE}/jobs/${jobId}/save`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({})
        });
        const data = await res.json();
        
        const icon = btn.querySelector('i');
        if (data.saved) {
            allSavedJobIds.add(jobId);
            btn.classList.add('saved');
            icon.className = 'fas fa-bookmark';
            showToast('Job saved to your bookmarks!', 'success');
        } else {
            allSavedJobIds.delete(jobId);
            btn.classList.remove('saved');
            icon.className = 'far fa-bookmark';
            showToast('Job removed from bookmarks.', 'info');
        }

        const counter = document.getElementById('saved-jobs-counter');
        if (counter) counter.textContent = allSavedJobIds.size;

        if (currentFilter.saved_only) {
            fetchAndRenderJobs();
        }
    } catch (err) {
        console.error('Error saving job:', err);
        showToast('Failed to update bookmark', 'error');
    }
}

async function syncJoobleJobs(showFeedback = false, queryOverride = null, categoryOverride = null) {
    const syncBtn = document.getElementById('btn-sync-live-jobs');
    try {
        if (syncBtn && showFeedback) {
            syncBtn.disabled = true;
            syncBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Fetching from Jooble...';
        }

        const cat = categoryOverride || (currentFilter.category !== 'all' ? currentFilter.category : null);
        const q = queryOverride || currentFilter.query || (cat ? null : 'Software Engineer');

        const res = await fetch(`${API_BASE}/jobs/sync-live`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                query: q,
                category: cat,
                location: currentFilter.location || 'India',
                limit: 20
            })
        });

        if (res.ok) {
            const data = await res.json();
            if (data.success === false) {
                if (showFeedback) {
                    showToast(data.error || 'Jooble API connection issue', 'error');
                }
                return;
            }
            const count = data.total_returned || (data.jobs ? data.jobs.length : 0);
            const added = data.new_added || 0;
            if (showFeedback) {
                showToast(`Synced ${count} live jobs via Jooble (${added} new indexed)!`, 'success');
            }
            await fetchAndRenderJobs();
        } else {
            const errData = await res.json().catch(() => ({}));
            if (showFeedback) {
                showToast(errData.error || 'Jooble API connection issue', 'error');
            }
        }
    } catch (err) {
        console.error('Error syncing Jooble jobs:', err);
        if (showFeedback) {
            showToast('Unable to connect to Jooble API feed', 'info');
        }
    } finally {
        if (syncBtn && showFeedback) {
            syncBtn.disabled = false;
            syncBtn.innerHTML = '<i class="fas fa-satellite-dish"></i> Fetch Live Jooble Jobs';
        }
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
