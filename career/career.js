/**
 * GradeWise AI - Career & Placement Ecosystem
 * Career Hub Dashboard Controller (career.js)
 */

document.addEventListener('DOMContentLoaded', () => {
    initCareerHub();
});

const API_BASE = '/api';
const STUDENT_ID = 1; // Default verified LPU student record

async function initCareerHub() {
    setupCurrentYear();
    await loadCareerDashboard();
}

function setupCurrentYear() {
    const yearEl = document.getElementById('current-year');
    if (yearEl) {
        yearEl.textContent = new Date().getFullYear();
    }
}

/**
 * Fetch and render full career dashboard
 */
async function loadCareerDashboard() {
    try {
        const response = await fetch(`${API_BASE}/career/dashboard?student_id=${STUDENT_ID}`);
        if (!response.ok) {
            throw new Error(`Failed to load dashboard: ${response.statusText}`);
        }
        const data = await response.json();
        
        renderHeroProfile(data.student, data.readiness);
        renderReadinessGauge(data.readiness);
        renderStatistics(data.stats);
        renderRecommendedJobs(data.recommended_jobs);
        renderRecentApplications(data.recent_applications);
        renderActiveResume(data.active_resume);
        renderUpcomingDeadlines(data.upcoming_deadlines);
        renderCareerRoadmap(data.recommendations);

    } catch (error) {
        console.error('Error loading career dashboard:', error);
        showToast('Unable to load live career data. Showing local academic snapshot.', 'info');
    }
}

/**
 * Render Hero Section with Student Academic Profile
 */
function renderHeroProfile(student, readiness) {
    if (!student) return;

    const greetingEl = document.getElementById('hero-student-greeting');
    if (greetingEl) {
        greetingEl.textContent = `Welcome back, ${student.name.split(' ')[0]}!`;
    }

    const roleEl = document.getElementById('hero-target-role');
    if (roleEl) {
        roleEl.innerHTML = `<i class="fas fa-briefcase"></i> ${student.career_role || student.career_goal || 'Cloud & DevOps Engineer'}`;
    }

    const cgpaEl = document.getElementById('hero-student-cgpa');
    if (cgpaEl) {
        cgpaEl.innerHTML = `<i class="fas fa-award"></i> Current CGPA: ${Number(student.current_cgpa || 7.06).toFixed(2)}`;
    }

    const progEl = document.getElementById('hero-student-program');
    if (progEl) {
        progEl.innerHTML = `<i class="fas fa-graduation-cap"></i> ${student.program || 'B.Tech (CSE - AI and ML)'}`;
    }

    const gradEl = document.getElementById('hero-grad-year');
    if (gradEl) {
        gradEl.innerHTML = `<i class="fas fa-calendar-check"></i> Class of ${student.graduation_year || 2026}`;
    }
}

/**
 * Render Circular Placement Readiness Gauge
 */
function renderReadinessGauge(readiness) {
    if (!readiness) return;

    const scoreNumEl = document.getElementById('readiness-score-num');
    const bandTextEl = document.getElementById('readiness-band-text');
    const circleEl = document.getElementById('readiness-svg-circle');

    const score = Math.max(0, Math.min(100, readiness.score || 74));
    
    if (scoreNumEl) {
        scoreNumEl.textContent = score;
    }

    if (bandTextEl) {
        bandTextEl.textContent = readiness.band || 'Good Candidate Profile';
        if (score >= 80) {
            bandTextEl.style.background = '#dcfce7';
            bandTextEl.style.color = '#15803d';
        } else if (score >= 65) {
            bandTextEl.style.background = '#e0f2fe';
            bandTextEl.style.color = '#0369a1';
        } else {
            bandTextEl.style.background = '#fef3c7';
            bandTextEl.style.color = '#b45309';
        }
    }

    if (circleEl) {
        // Circumference for r=50 is 2 * PI * 50 = ~314.159
        const circumference = 314.159;
        const offset = circumference - (score / 100) * circumference;
        circleEl.style.strokeDashoffset = offset;
        
        if (score >= 80) {
            circleEl.setAttribute('stroke', '#10b981'); // emerald
        } else if (score >= 65) {
            circleEl.setAttribute('stroke', '#58cc02'); // duo green
        } else {
            circleEl.setAttribute('stroke', '#f59e0b'); // amber
        }
    }
}

/**
 * Render 4 Statistics Cards
 */
function renderStatistics(stats) {
    if (!stats) return;

    const jobsEl = document.getElementById('stat-jobs-count');
    if (jobsEl) jobsEl.textContent = stats.jobs_available || 12;

    const appsEl = document.getElementById('stat-apps-count');
    if (appsEl) appsEl.textContent = stats.applications_submitted || 0;

    const interviewsEl = document.getElementById('stat-interviews-count');
    if (interviewsEl) interviewsEl.textContent = stats.interviews_scheduled || 0;

    const shortlistEl = document.getElementById('stat-shortlist-count');
    if (shortlistEl) shortlistEl.textContent = stats.shortlisted_offers || 0;
}

/**
 * Render Recommended Jobs on Dashboard
 */
function renderRecommendedJobs(jobs) {
    const container = document.getElementById('recommended-jobs-container');
    if (!container) return;

    if (!jobs || jobs.length === 0) {
        container.innerHTML = `
            <div style="text-align: center; padding: 24px; color: var(--color-silver);">
                <i class="fas fa-briefcase fa-2x" style="opacity: 0.5; margin-bottom: 8px;"></i>
                <p>No job recommendations available right now.</p>
                <a href="jobs.html" class="btn btn-primary" style="margin-top: 10px; font-size: 13px;">Browse All Jobs</a>
            </div>
        `;
        return;
    }

    // Show up to 4 recommendations on hub
    const topJobs = jobs.slice(0, 4);

    container.innerHTML = topJobs.map(job => {
        const skills = (job.skills || []).slice(0, 3);
        const logoUrl = (typeof window.getCompanyLogo === 'function')
            ? window.getCompanyLogo(job.company, job.company_logo)
            : (job.company_logo || 'assets/companies/default.svg');
        
        return `
            <div class="career-job-item">
                <img src="${logoUrl}" alt="${job.company}" class="career-company-logo" onerror="this.onerror=null; this.src='assets/companies/default.svg';">
                <div class="career-job-info">
                    <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                        <h4 class="career-job-title">${escapeHtml(job.title)}</h4>
                        ${job.is_verified ? '<span class="career-tag" style="background:#dcfce7; color:#15803d; font-size: 10px; padding: 2px 6px;"><i class="fas fa-check-circle"></i> Verified</span>' : ''}
                    </div>
                    <div class="career-job-meta">
                        <span><i class="fas fa-building"></i> ${escapeHtml(job.company)}</span>
                        <span><i class="fas fa-map-marker-alt"></i> ${escapeHtml(job.location)}</span>
                        ${job.salary_range ? `<span><i class="fas fa-money-bill-wave"></i> ${escapeHtml(job.salary_range)}</span>` : ''}
                    </div>
                    <div class="career-job-tags">
                        <span class="career-tag blue">${escapeHtml(job.job_type || 'Full-time')}</span>
                        <span class="career-tag purple">${escapeHtml(job.work_mode || 'On-site')}</span>
                        ${skills.map(s => `<span class="career-tag">${escapeHtml(s)}</span>`).join('')}
                    </div>
                </div>
                <div class="career-job-actions">
                    <a href="job-details.html?id=${job.id}" class="btn btn-outline" style="font-size: 12px; padding: 6px 12px; min-height: 32px;">
                        Details
                    </a>
                    <button onclick="toggleSaveJobHub(${job.id}, this)" class="btn btn-secondary" style="font-size: 12px; padding: 6px 10px; min-height: 32px;" title="Bookmark Job">
                        <i class="far fa-bookmark"></i>
                    </button>
                </div>
            </div>
        `;
    }).join('');
}

/**
 * Render Recent Applications List
 */
function renderRecentApplications(apps) {
    const container = document.getElementById('recent-apps-container');
    if (!container) return;

    if (!apps || apps.length === 0) {
        container.innerHTML = `
            <div style="text-align: center; padding: 20px; color: var(--color-silver);">
                <i class="fas fa-folder-open fa-2x" style="opacity: 0.4; margin-bottom: 8px;"></i>
                <p style="margin: 0; font-size: 13px;">No applications tracked yet.</p>
                <p style="margin: 4px 0 12px; font-size: 12px;">Save opportunities from the Job Finder to track your progress.</p>
                <a href="jobs.html" class="btn btn-outline" style="font-size: 12px; padding: 6px 14px;">Browse Opportunities</a>
            </div>
        `;
        return;
    }

    container.innerHTML = apps.slice(0, 3).map(app => {
        let badgeColor = '#64748b';
        let badgeBg = '#f1f5f9';
        
        if (app.status === 'Offer Received' || app.status === 'Selected') {
            badgeColor = '#15803d'; badgeBg = '#dcfce7';
        } else if (app.status === 'Interview Scheduled') {
            badgeColor = '#7e22ce'; badgeBg = '#f3e8ff';
        } else if (app.status === 'Applied' || app.status === 'Shortlisted') {
            badgeColor = '#0369a1'; badgeBg = '#e0f2fe';
        } else if (app.status === 'Rejected') {
            badgeColor = '#b91c1c'; badgeBg = '#fee2e2';
        }

        return `
            <div style="display: flex; align-items: center; justify-content: space-between; padding: 12px 0; border-bottom: 1px solid #f1f5f9;">
                <div>
                    <h4 style="margin: 0; font-size: 13.5px; font-weight: 700; color: var(--color-almost-black);">${escapeHtml(app.job_title)}</h4>
                    <span style="font-size: 12px; color: var(--color-silver);">${escapeHtml(app.company_name)} • Applied: ${app.applied_date ? app.applied_date.substring(0, 10) : 'Recent'}</span>
                </div>
                <span style="font-size: 11.5px; font-weight: 800; padding: 4px 10px; border-radius: 999px; background: ${badgeBg}; color: ${badgeColor};">
                    ${escapeHtml(app.status)}
                </span>
            </div>
        `;
    }).join('');
}

/**
 * Render Active Resume Summary
 */
function renderActiveResume(resume) {
    const titleEl = document.getElementById('resume-card-title');
    const badgeEl = document.getElementById('resume-ats-badge');

    if (!resume) {
        if (titleEl) titleEl.textContent = 'Primary SDE Resume';
        if (badgeEl) badgeEl.textContent = 'ATS 75/100';
        return;
    }

    if (titleEl) {
        titleEl.textContent = resume.title || 'Primary Engineering Resume';
    }

    if (badgeEl) {
        const ats = resume.ats_score || 75;
        badgeEl.textContent = `ATS ${ats}/100`;
        if (ats >= 80) {
            badgeEl.style.background = '#dcfce7';
            badgeEl.style.color = '#15803d';
        } else if (ats >= 70) {
            badgeEl.style.background = '#f3e8ff';
            badgeEl.style.color = '#7e22ce';
        } else {
            badgeEl.style.background = '#fef3c7';
            badgeEl.style.color = '#b45309';
        }
    }
}

/**
 * Render Upcoming Deadlines List
 */
function renderUpcomingDeadlines(deadlines) {
    const container = document.getElementById('upcoming-deadlines-container');
    if (!container) return;

    if (!deadlines || deadlines.length === 0) {
        container.innerHTML = `
            <div style="padding: 10px 0; font-size: 13px; color: var(--color-silver);">
                <i class="far fa-calendar-check" style="color: #10b981; margin-right: 6px;"></i> All target application deadlines on track.
            </div>
        `;
        return;
    }

    container.innerHTML = deadlines.slice(0, 3).map(d => `
        <div style="display: flex; align-items: center; justify-content: space-between; padding: 10px 0; border-bottom: 1px solid #f1f5f9;">
            <div style="display: flex; align-items: center; gap: 10px;">
                <div style="width: 32px; height: 32px; border-radius: 8px; background: #fffbeb; color: #d97706; display: flex; align-items: center; justify-content: center; font-size: 13px;">
                    <i class="far fa-clock"></i>
                </div>
                <div>
                    <h5 style="margin: 0; font-size: 13px; font-weight: 700; color: var(--color-almost-black);">${escapeHtml(d.title)}</h5>
                    <span style="font-size: 11.5px; color: var(--color-silver);">${escapeHtml(d.company)}</span>
                </div>
            </div>
            <span style="font-size: 11.5px; font-weight: 800; color: #b45309; background: #fef3c7; padding: 3px 8px; border-radius: 6px;">
                ${escapeHtml(d.deadline)}
            </span>
        </div>
    `).join('');
}

/**
 * Render Personalized AI Recommendations
 */
function renderCareerRoadmap(recommendations) {
    const container = document.getElementById('career-recs-container');
    if (!container) return;

    if (!recommendations || recommendations.length === 0) {
        container.innerHTML = `
            <div style="padding: 10px 0; font-size: 13px; color: var(--color-silver);">
                Your profile matches well with target entry-level criteria!
            </div>
        `;
        return;
    }

    container.innerHTML = recommendations.map(rec => {
        let priorityColor = '#0284c7';
        let priorityBg = '#e0f2fe';
        if (rec.priority === 'High') {
            priorityColor = '#dc2626';
            priorityBg = '#fee2e2';
        } else if (rec.priority === 'Medium') {
            priorityColor = '#d97706';
            priorityBg = '#fef3c7';
        }

        return `
            <div style="padding: 12px; background: #f8fafc; border-radius: 12px; margin-bottom: 10px; border-left: 3px solid ${priorityColor};">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px;">
                    <span style="font-size: 10.5px; font-weight: 800; text-transform: uppercase; padding: 2px 6px; border-radius: 4px; background: ${priorityBg}; color: ${priorityColor};">
                        ${rec.priority} Priority • ${rec.category || 'Career'}
                    </span>
                    ${rec.action_url ? `<a href="${rec.action_url}" style="font-size: 11px; font-weight: 800; color: var(--career-primary); text-decoration: none;">Take Action &rarr;</a>` : ''}
                </div>
                <h5 style="margin: 4px 0 2px; font-size: 13px; font-weight: 800; color: var(--color-almost-black);">${escapeHtml(rec.title)}</h5>
                <p style="margin: 0; font-size: 12px; color: var(--color-graphite); line-height: 1.4;">${escapeHtml(rec.detail)}</p>
            </div>
        `;
    }).join('');
}

/**
 * Bookmark job from Hub
 */
async function toggleSaveJobHub(jobId, buttonEl) {
    try {
        const response = await fetch(`${API_BASE}/jobs/${jobId}/save`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ student_id: STUDENT_ID })
        });
        const result = await response.json();
        
        const icon = buttonEl.querySelector('i');
        if (result.saved) {
            icon.className = 'fas fa-bookmark';
            icon.style.color = 'var(--career-primary)';
            showToast('Job saved to your bookmarks!', 'success');
        } else {
            icon.className = 'far fa-bookmark';
            icon.style.color = '';
            showToast('Job removed from bookmarks.', 'info');
        }
    } catch (err) {
        console.error('Error saving job:', err);
        showToast('Failed to update bookmark', 'error');
    }
}

/**
 * Toast Notification Utility
 */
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
