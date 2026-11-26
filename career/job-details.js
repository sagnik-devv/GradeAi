/**
 * GradeWise AI - Job Details Controller (job-details.js)
 */

document.addEventListener('DOMContentLoaded', () => {
    initJobDetails();
});

const API_BASE = '/api';
const STUDENT_ID = 1;
const STUDENT_CGPA = 7.06;
let currentJob = null;
let isSaved = false;

async function initJobDetails() {
    setupCurrentYear();
    const urlParams = new URLSearchParams(window.location.search);
    const jobId = urlParams.get('id');

    if (!jobId) {
        window.location.href = 'jobs.html';
        return;
    }

    await loadJobDetails(jobId);
    setupActionListeners(jobId);
}

function setupCurrentYear() {
    const yearEl = document.getElementById('current-year');
    if (yearEl) yearEl.textContent = new Date().getFullYear();
}

async function loadJobDetails(jobId) {
    try {
        const res = await fetch(`${API_BASE}/jobs/${jobId}?student_id=${STUDENT_ID}`);
        if (!res.ok) throw new Error('Job opening not found');
        const data = await res.json();
        currentJob = data.job;

        renderJobDetails(currentJob);
        document.getElementById('job-loading-wrap').style.display = 'none';
        document.getElementById('job-detail-content').style.display = 'block';

        // Check if saved
        await checkIsSaved(jobId);

    } catch (err) {
        console.error('Error fetching job details:', err);
        document.getElementById('job-loading-wrap').innerHTML = `
            <div style="color: #dc2626;">
                <i class="fas fa-exclamation-circle fa-3x"></i>
                <h3 style="margin-top: 14px;">Opportunity Not Found</h3>
                <p>The requested opening might have expired or been filled.</p>
                <a href="jobs.html" class="btn btn-primary" style="margin-top: 10px;">Return to Job Finder</a>
            </div>
        `;
    }
}

function renderJobDetails(job) {
    document.title = `${job.title} at ${job.company} | GradeWise AI`;

    // Hero
    const logoImg = document.getElementById('detail-company-logo');
    const logoUrl = (typeof window.getCompanyLogo === 'function')
        ? window.getCompanyLogo(job.company, job.company_logo)
        : (job.company_logo || 'assets/companies/default.svg');
    logoImg.src = logoUrl;
    logoImg.onerror = () => {
        logoImg.onerror = null;
        logoImg.src = 'assets/companies/default.svg';
    };

    document.getElementById('detail-company-name').textContent = job.company;
    document.getElementById('detail-job-title').textContent = job.title;
    document.getElementById('detail-location').textContent = job.location || 'India';
    document.getElementById('detail-work-mode').textContent = job.work_mode || 'On-site';
    document.getElementById('detail-job-type').textContent = job.job_type || 'Full-time';
    document.getElementById('detail-salary').textContent = job.salary_range || 'Competitive / As per Tier Policy';
    document.getElementById('detail-deadline').textContent = job.application_deadline || 'Open until filled';

    // Apply button
    const applyBtn = document.getElementById('btn-apply-external');
    if (job.apply_url) {
        applyBtn.href = job.apply_url;
    } else {
        applyBtn.href = '#';
        applyBtn.onclick = () => showToast('Official portal link not available. Check campus placement drive notice.', 'info');
    }

    // Overview & Description
    document.getElementById('detail-description').innerHTML = `<p>${escapeHtml(job.description || 'Join our engineering team to solve challenging technical problems.')}</p>`;

    // Responsibilities
    const respList = document.getElementById('detail-responsibilities');
    const responsibilities = job.responsibilities || [
        'Design, build, and maintain high-performance, reusable, and reliable code.',
        'Collaborate with cross-functional product and engineering teams.',
        'Participate in architectural reviews and automated testing pipelines.',
        'Continuously discover, evaluate, and implement new technologies to maximize development efficiency.'
    ];
    respList.innerHTML = responsibilities.map(r => `<li>${escapeHtml(r)}</li>`).join('');

    // Qualifications
    const qualList = document.getElementById('detail-qualifications');
    const qualifications = job.qualifications || [
        `Pursuing or completed B.Tech / B.E. in Computer Science, IT, or related technical disciplines.`,
        `Minimum CGPA requirement: ${job.min_cgpa || '6.5'} or equivalent academic grade.`,
        `Proficiency with modern programming languages and data structures.`,
        `Strong analytical and problem-solving skills.`
    ];
    qualList.innerHTML = qualifications.map(q => `<li>${escapeHtml(q)}</li>`).join('');

    // Skills
    const skillsWrap = document.getElementById('detail-skills-wrap');
    const skills = job.skills || ['Python', 'SQL', 'Git', 'Data Structures'];
    skillsWrap.innerHTML = skills.map(s => `<span class="skill-tag" style="font-size: 13px; padding: 6px 12px;">${escapeHtml(s)}</span>`).join('');

    // Eligibility Card
    const eligCard = document.getElementById('detail-eligibility-card');
    const eligIcon = document.getElementById('detail-eligibility-icon');
    const eligTitle = document.getElementById('detail-eligibility-title');
    const eligDesc = document.getElementById('detail-eligibility-desc');

    const minCgpa = job.min_cgpa || 6.5;
    const isEligible = STUDENT_CGPA >= minCgpa;

    if (isEligible) {
        eligCard.className = 'eligibility-assessment-card';
        eligIcon.className = 'fas fa-clipboard-check fa-lg';
        eligIcon.style.color = '#15803d';
        eligTitle.textContent = 'Placement Eligibility: Verified Eligible';
        eligTitle.style.color = '#15803d';
        eligDesc.textContent = `Your current CGPA (${STUDENT_CGPA}) satisfies the recruiter's threshold (${minCgpa}). No active backlogs recorded.`;
    } else {
        const gap = (minCgpa - STUDENT_CGPA).toFixed(2);
        eligCard.className = 'eligibility-assessment-card ineligible';
        eligIcon.className = 'fas fa-exclamation-triangle fa-lg';
        eligIcon.style.color = '#dc2626';
        eligTitle.textContent = 'Placement Eligibility: Below Cutoff';
        eligTitle.style.color = '#dc2626';
        eligDesc.textContent = `Recruiter requires minimum ${minCgpa} CGPA. Current gap is ${gap} points. Use the target CGPA forecaster to raise your score.`;
    }

    // Company info
    if (job.company) {
        document.getElementById('detail-company-about').textContent = `${job.company} is actively recruiting for on-campus and off-campus early career roles.`;
        document.getElementById('detail-company-website').href = job.apply_url || `https://www.google.com/search?q=${encodeURIComponent(job.company + ' careers')}`;
    }
}

async function checkIsSaved(jobId) {
    try {
        const res = await fetch(`${API_BASE}/jobs/saved?student_id=${STUDENT_ID}`);
        if (res.ok) {
            const data = await res.json();
            const savedJobs = data.saved_jobs || [];
            isSaved = savedJobs.some(j => j.id == jobId);
            updateSaveButtonUI();
        }
    } catch (e) {
        console.error(e);
    }
}

function updateSaveButtonUI() {
    const btn = document.getElementById('btn-save-job-detail');
    if (!btn) return;

    if (isSaved) {
        btn.innerHTML = `<i class="fas fa-bookmark" style="color: var(--career-primary);"></i> Saved in Bookmarks`;
        btn.classList.add('btn-primary');
        btn.classList.remove('btn-outline');
    } else {
        btn.innerHTML = `<i class="far fa-bookmark"></i> Save Job`;
        btn.classList.remove('btn-primary');
        btn.classList.add('btn-outline');
    }
}

function setupActionListeners(jobId) {
    // Save button
    const saveBtn = document.getElementById('btn-save-job-detail');
    if (saveBtn) {
        saveBtn.addEventListener('click', async () => {
            try {
                const res = await fetch(`${API_BASE}/jobs/${jobId}/save`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ student_id: STUDENT_ID })
                });
                const data = await res.json();
                isSaved = data.saved;
                updateSaveButtonUI();
                showToast(isSaved ? 'Job saved to your bookmarks!' : 'Job removed from bookmarks.', isSaved ? 'success' : 'info');
            } catch (err) {
                console.error(err);
                showToast('Failed to update bookmark', 'error');
            }
        });
    }

    // Track in applications
    const trackBtn = document.getElementById('btn-track-application');
    if (trackBtn) {
        trackBtn.addEventListener('click', async () => {
            if (!currentJob) return;

            try {
                trackBtn.disabled = true;
                trackBtn.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Adding...`;

                const res = await fetch(`${API_BASE}/applications/create`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        student_id: STUDENT_ID,
                        job_id: currentJob.id,
                        company_name: currentJob.company,
                        job_title: currentJob.title,
                        status: 'Applied',
                        location: currentJob.location,
                        salary_offered: currentJob.salary_range,
                        job_url: currentJob.apply_url,
                        application_deadline: currentJob.application_deadline,
                        notes: `Added from Job Details on ${new Date().toLocaleDateString()}`
                    })
                });

                if (res.ok) {
                    showToast('Successfully added to your Applications Tracker!', 'success');
                    trackBtn.innerHTML = `<i class="fas fa-check"></i> In Application Pipeline`;
                    trackBtn.style.color = '#15803d';
                    trackBtn.style.borderColor = '#86efac';
                } else {
                    const errData = await res.json();
                    showToast(errData.message || 'Already in your applications list', 'info');
                    trackBtn.innerHTML = `<i class="fas fa-check"></i> Already Tracked`;
                }
            } catch (err) {
                console.error(err);
                showToast('Failed to track application', 'error');
                trackBtn.disabled = false;
                trackBtn.innerHTML = `<i class="fas fa-plus"></i> Track in Applications`;
            }
        });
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
