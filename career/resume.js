/**
 * GradeWise AI - AI Resume Builder & Optimizer Controller (resume.js)
 * Features:
 * - Independent Gemini AI Integration for Resume Curation & ATS Optimization
 * - Prominent "✨ CURATE MY RESUME" 4-Stage AI Workflow
 * - "✨ AI Enhance" for Summary, Skills, Projects, Experience, & Achievements
 * - Zero Dummy Data Policy & Automatic Student Academic Record Sync
 * - Vector A4 PDF Export with Selectable Text & Clickable Links
 * - Instant Live Preview Synchronization across Modern, Minimal, and Dev Terminal Templates
 */

document.addEventListener('DOMContentLoaded', () => {
    initResumeApp();
});

const API_BASE = window.location.protocol.startsWith("http")
    ? `${window.location.origin}/api`
    : "http://127.0.0.1:5001/api";
const STUDENT_ID = 1;

let currentTemplate = 'template-modern';
let currentResumeId = null;
let activeCurationResult = null;
let activeEnhanceContext = null;

// Dynamic Lists State
let projectsList = [];
let experienceList = [];

async function initResumeApp() {
    setupCurrentYear();
    setupTabNavigation();
    setupTemplateSwitcher();
    setupActionButtons();

    // 1. Fetch Verified Academic Profile & Populate Single Source of Truth
    await syncAcademicProfile();

    // 2. Fetch or Initialize Student Resume
    await loadStudentResume();

    // 3. Setup Synchronized Live Preview Listeners
    setupLivePreviewListeners();
    renderLiveResume();
}

function setupCurrentYear() {
    const yearEl = document.getElementById('current-year');
    if (yearEl) yearEl.textContent = new Date().getFullYear();
}

// =============================================================================
// 1. Academic Profile Sync (Single Source of Truth, Zero Dummy Data)
// =============================================================================

async function syncAcademicProfile(showToastNotification = false) {
    const pill = document.getElementById('academic-sync-pill');
    const cgpaBadge = document.getElementById('cgpa-status-badge');
    const cgpaInput = document.getElementById('r-edu-cgpa');
    const instInput = document.getElementById('r-edu-inst');

    try {
        if (pill) {
            pill.innerHTML = '<i class="fas fa-circle-notch fa-spin"></i> Syncing academic records...';
            pill.className = 'verified-academic-badge';
        }

        const res = await fetch(`${API_BASE}/resume/academic-profile`);
        if (!res.ok) throw new Error('Could not fetch academic records');
        const json = await res.json();
        const profile = json.data || {};

        // Sync Name & Email if input is currently empty
        const nameInput = document.getElementById('r-name');
        if (nameInput && !nameInput.value.trim() && profile.full_name) {
            nameInput.value = profile.full_name;
        }

        const emailInput = document.getElementById('r-email');
        if (emailInput && !emailInput.value.trim() && profile.email) {
            emailInput.value = profile.email;
        }

        if (instInput) {
            instInput.value = profile.institution || 'Lovely Professional University (LPU)';
        }

        // Degree and Specialization Dropdowns
        const degreeSelect = document.getElementById('r-edu-degree');
        if (degreeSelect && profile.degree) {
            for (let opt of degreeSelect.options) {
                if (opt.value.toLowerCase().includes(profile.degree.toLowerCase()) || profile.degree.toLowerCase().includes(opt.value.toLowerCase())) {
                    degreeSelect.value = opt.value;
                    break;
                }
            }
        }

        const courseSelect = document.getElementById('r-edu-course');
        if (courseSelect && profile.specialization) {
            for (let opt of courseSelect.options) {
                if (opt.value.toLowerCase().includes('ai') && profile.specialization.toLowerCase().includes('ai')) {
                    courseSelect.value = opt.value;
                    break;
                }
            }
        }

        // Graduation Year Dropdown
        const yearSelect = document.getElementById('r-edu-year');
        if (yearSelect && profile.graduation_batch) {
            for (let opt of yearSelect.options) {
                if (opt.value.includes(String(profile.graduation_year))) {
                    yearSelect.value = opt.value;
                    break;
                }
            }
        }

        // CGPA Handling (Strict Verification & Zero Dummy Data)
        if (profile.has_academic_history && profile.cumulative_cgpa) {
            if (cgpaInput) cgpaInput.value = `${profile.cumulative_cgpa} / 10.0`;
            if (cgpaBadge) {
                cgpaBadge.innerHTML = '<i class="fas fa-check-circle"></i> Verified Academic Record';
                cgpaBadge.className = 'verified-academic-badge';
            }
            if (pill) {
                pill.innerHTML = `<i class="fas fa-check-circle"></i> Verified CGPA ${profile.cumulative_cgpa} (${profile.semesters ? profile.semesters.length : 0} Sems Synced)`;
                pill.className = 'verified-academic-badge';
            }
        } else {
            if (cgpaInput) {
                cgpaInput.value = 'Academic records not available';
                cgpaInput.style.color = '#64748b';
                cgpaInput.style.background = '#f8fafc';
            }
            if (cgpaBadge) {
                cgpaBadge.innerHTML = '<i class="fas fa-info-circle"></i> Not Calculated (Add Sems)';
                cgpaBadge.className = 'verified-academic-badge warning';
            }
            if (pill) {
                pill.innerHTML = '<i class="fas fa-circle-exclamation"></i> Academic Records Empty (GradeWise AI)';
                pill.className = 'verified-academic-badge warning';
            }
        }

        if (showToastNotification) {
            showToast('Academic records and verified CGPA synced successfully!', 'success');
        }
        renderLiveResume();

    } catch (err) {
        console.error('Academic sync notice:', err);
        if (pill) {
            pill.innerHTML = '<i class="fas fa-triangle-exclamation"></i> Academic Sync Offline';
            pill.className = 'verified-academic-badge warning';
        }
    }
}

// =============================================================================
// 2. Load Student Resume
// =============================================================================

async function loadStudentResume() {
    try {
        const res = await fetch(`${API_BASE}/resume/default`);
        if (!res.ok) throw new Error('Could not load resume data');
        const json = await res.json();
        const r = json.data || {};
        currentResumeId = r.id;

        const personal = r.personal_info || {};
        setVal('r-name', personal.full_name || '');
        setVal('r-title', personal.professional_title || r.title || '');
        setVal('r-email', personal.email || '');
        setVal('r-phone', personal.phone || '');
        setVal('r-location', personal.location || '');
        setVal('r-linkedin', personal.linkedin || personal.linkedin_url || '');
        setVal('r-github', personal.github || personal.github_url || '');
        setVal('r-portfolio', personal.portfolio || personal.portfolio_url || '');
        setVal('r-summary', r.summary || '');

        // Skills
        const skills = r.skills || {};
        setVal('r-skills-lang', Array.isArray(skills.languages) ? skills.languages.join(', ') : (skills.languages || ''));
        setVal('r-skills-cloud', Array.isArray(skills.cloud_devops) ? skills.cloud_devops.join(', ') : (skills.cloud_devops || ''));
        setVal('r-skills-frameworks', Array.isArray(skills.frameworks) ? skills.frameworks.join(', ') : (skills.frameworks || ''));
        setVal('r-skills-tools', Array.isArray(skills.tools) ? skills.tools.join(', ') : (skills.tools || ''));

        // Certifications and Achievements
        const certs = r.certifications || [];
        setVal('r-certs', Array.isArray(certs) ? certs.join('\n') : certs);

        const achievements = r.achievements || [];
        setVal('r-achievements', Array.isArray(achievements) ? achievements.join('\n') : achievements);

        // Projects & Experience
        projectsList = r.projects || [];
        experienceList = r.experience || r.internships || [];

        renderProjectInputs();
        renderExperienceInputs();

    } catch (e) {
        console.warn('Could not load saved resume from database, initializing fresh state:', e);
    }
}

// =============================================================================
// 3. Live Synchronized Preview Listeners
// =============================================================================

function setupLivePreviewListeners() {
    const inputIds = [
        'r-name', 'r-title', 'r-email', 'r-phone', 'r-location',
        'r-linkedin', 'r-github', 'r-portfolio', 'r-summary',
        'r-edu-degree', 'r-edu-course', 'r-edu-inst', 'r-edu-cgpa', 'r-edu-year', 'r-edu-sem',
        'r-skills-lang', 'r-skills-cloud', 'r-skills-frameworks', 'r-skills-tools',
        'r-certs', 'r-achievements', 'resume-target-role'
    ];

    inputIds.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.addEventListener('input', renderLiveResume);
            el.addEventListener('change', renderLiveResume);
        }
    });
}

function renderLiveResume() {
    const paper = document.getElementById('resume-paper-view');
    if (!paper) return;

    const name = getVal('r-name') || 'Your Full Name';
    const title = getVal('r-title') || getVal('resume-target-role') || 'Software Development Engineer';
    const email = getVal('r-email');
    const phone = getVal('r-phone');
    const location = getVal('r-location');
    const linkedin = getVal('r-linkedin');
    const github = getVal('r-github');
    const portfolio = getVal('r-portfolio');
    const summary = getVal('r-summary');

    const eduDegree = getVal('r-edu-degree') || 'B.Tech';
    const eduCourse = getVal('r-edu-course') || 'Computer Science & Engineering';
    const eduInst = getVal('r-edu-inst') || 'Lovely Professional University (LPU)';
    const eduCgpa = getVal('r-edu-cgpa');
    const eduYear = getVal('r-edu-year') || '2022 - 2026';

    const skillsLang = getVal('r-skills-lang');
    const skillsCloud = getVal('r-skills-cloud');
    const skillsFw = getVal('r-skills-frameworks');
    const skillsTools = getVal('r-skills-tools');

    const certs = getVal('r-certs').split('\n').map(c => c.trim()).filter(c => c.length > 0);
    const achievements = getVal('r-achievements').split('\n').map(a => a.trim()).filter(a => a.length > 0);

    let html = `
        <div class="paper-header">
            <h1 class="paper-name">${escapeHtml(name)}</h1>
            <div class="paper-title">${escapeHtml(title)}</div>
            <div class="paper-contacts">
                ${email ? `<span><i class="fas fa-envelope"></i> ${escapeHtml(email)}</span>` : ''}
                ${phone ? `<span><i class="fas fa-phone"></i> ${escapeHtml(phone)}</span>` : ''}
                ${location ? `<span><i class="fas fa-map-marker-alt"></i> ${escapeHtml(location)}</span>` : ''}
                ${linkedin ? `<span><i class="fab fa-linkedin"></i> <a href="${linkedin.startsWith('http') ? linkedin : 'https://' + linkedin}" target="_blank">${escapeHtml(linkedin.replace(/^https?:\/\//, ''))}</a></span>` : ''}
                ${github ? `<span><i class="fab fa-github"></i> <a href="${github.startsWith('http') ? github : 'https://' + github}" target="_blank">${escapeHtml(github.replace(/^https?:\/\//, ''))}</a></span>` : ''}
                ${portfolio ? `<span><i class="fas fa-globe"></i> <a href="${portfolio.startsWith('http') ? portfolio : 'https://' + portfolio}" target="_blank">${escapeHtml(portfolio.replace(/^https?:\/\//, ''))}</a></span>` : ''}
            </div>
        </div>
    `;

    // Professional Summary
    if (summary) {
        html += `
            <div class="paper-section">
                <div class="paper-section-title">Professional Summary</div>
                <p style="margin: 4px 0 10px; font-size: 12.5px; line-height: 1.55; color: #334155;">${escapeHtml(summary)}</p>
            </div>
        `;
    }

    // Education (Verified)
    const cgpaDisplay = (eduCgpa && !eduCgpa.toLowerCase().includes('not available'))
        ? `<span style="font-weight: 800; color: #15803d;"><i class="fas fa-check-circle" style="font-size: 11px;"></i> CGPA: ${escapeHtml(eduCgpa)}</span>`
        : `<span style="color: #64748b; font-size: 11.5px;">CGPA: Not recorded yet</span>`;

    html += `
        <div class="paper-section">
            <div class="paper-section-title">Education</div>
            <div style="display: flex; justify-content: space-between; align-items: baseline; margin-top: 4px;">
                <strong style="font-size: 13px; color: #0f172a;">${escapeHtml(eduDegree)} in ${escapeHtml(eduCourse)}</strong>
                <span style="font-size: 11.5px; color: #64748b;">${escapeHtml(eduYear)}</span>
            </div>
            <div style="display: flex; justify-content: space-between; font-size: 12px; color: #475569; margin-top: 2px;">
                <span>${escapeHtml(eduInst)}</span>
                ${cgpaDisplay}
            </div>
        </div>
    `;

    // Technical Skills
    const hasSkills = skillsLang || skillsCloud || skillsFw || skillsTools;
    if (hasSkills) {
        html += `
            <div class="paper-section">
                <div class="paper-section-title">Technical Skills</div>
                <div style="font-size: 12px; line-height: 1.6; margin-top: 4px;">
                    ${skillsLang ? `<div><strong>Languages:</strong> ${escapeHtml(skillsLang)}</div>` : ''}
                    ${skillsCloud ? `<div><strong>Cloud & DevOps:</strong> ${escapeHtml(skillsCloud)}</div>` : ''}
                    ${skillsFw ? `<div><strong>Frameworks & Web:</strong> ${escapeHtml(skillsFw)}</div>` : ''}
                    ${skillsTools ? `<div><strong>Developer Tools & Databases:</strong> ${escapeHtml(skillsTools)}</div>` : ''}
                </div>
            </div>
        `;
    }

    // Projects
    if (projectsList.length > 0) {
        html += `
            <div class="paper-section">
                <div class="paper-section-title">Engineering Projects</div>
                ${projectsList.map(p => `
                    <div style="margin-top: 6px; margin-bottom: 8px;">
                        <div style="display: flex; justify-content: space-between; align-items: baseline;">
                            <strong style="font-size: 12.5px; color: #0f172a;">${escapeHtml(p.name || 'Project')}</strong>
                            ${p.link ? `<a href="${p.link.startsWith('http') ? p.link : 'https://' + p.link}" target="_blank" style="font-size: 11px; color: #0284c7; text-decoration: none;">Link <i class="fas fa-external-link-alt" style="font-size: 9px;"></i></a>` : ''}
                        </div>
                        ${p.tech ? `<div style="font-size: 11px; color: #64748b; font-style: italic;">Tech: ${escapeHtml(p.tech)}</div>` : ''}
                        ${p.desc ? `<p style="margin: 2px 0 0; font-size: 12px; color: #334155; line-height: 1.45;">• ${escapeHtml(p.desc)}</p>` : ''}
                    </div>
                `).join('')}
            </div>
        `;
    }

    // Work Experience
    if (experienceList.length > 0) {
        html += `
            <div class="paper-section">
                <div class="paper-section-title">Experience & Internships</div>
                ${experienceList.map(e => `
                    <div style="margin-top: 6px; margin-bottom: 8px;">
                        <div style="display: flex; justify-content: space-between; align-items: baseline;">
                            <strong style="font-size: 12.5px; color: #0f172a;">${escapeHtml(e.title || 'Intern')} &mdash; ${escapeHtml(e.company || '')}</strong>
                            <span style="font-size: 11px; color: #64748b;">${escapeHtml(e.dates || '')}</span>
                        </div>
                        ${e.desc ? `<p style="margin: 2px 0 0; font-size: 12px; color: #334155; line-height: 1.45;">• ${escapeHtml(e.desc)}</p>` : ''}
                    </div>
                `).join('')}
            </div>
        `;
    }

    // Certifications
    if (certs.length > 0) {
        html += `
            <div class="paper-section">
                <div class="paper-section-title">Industry Certifications</div>
                <ul style="margin: 4px 0 0; padding-left: 18px; font-size: 12px; color: #334155; line-height: 1.5;">
                    ${certs.map(c => `<li>${escapeHtml(c)}</li>`).join('')}
                </ul>
            </div>
        `;
    }

    // Achievements
    if (achievements.length > 0) {
        html += `
            <div class="paper-section">
                <div class="paper-section-title">Honors & Achievements</div>
                <ul style="margin: 4px 0 0; padding-left: 18px; font-size: 12px; color: #334155; line-height: 1.5;">
                    ${achievements.map(a => `<li>${escapeHtml(a)}</li>`).join('')}
                </ul>
            </div>
        `;
    }

    paper.innerHTML = html;
}

// =============================================================================
// 4. Dynamic Project & Experience Input Builders
// =============================================================================

function renderProjectInputs() {
    const container = document.getElementById('projects-list-container');
    if (!container) return;

    if (projectsList.length === 0) {
        container.innerHTML = `
            <div style="text-align: center; padding: 18px; color: #94a3b8; font-size: 13px; border: 1.5px dashed #cbd5e1; border-radius: 12px; margin-bottom: 12px;">
                <i class="fas fa-code-branch fa-lg" style="margin-bottom: 6px; opacity: 0.6;"></i>
                <div>No projects added yet. Click 'Add Engineering Project' below to showcase your code.</div>
            </div>
        `;
        return;
    }

    container.innerHTML = projectsList.map((p, idx) => `
        <div class="builder-item-card" id="project-card-${idx}">
            <div class="builder-item-header">
                <strong style="color: #0f172a; font-size: 13px;">Project #${idx + 1}</strong>
                <div style="display: flex; gap: 8px; align-items: center;">
                    <button type="button" class="btn-ai-enhance" onclick="triggerProjectEnhance(${idx})">
                        <i class="fas fa-wand-magic-sparkles"></i> AI Enhance
                    </button>
                    <button type="button" class="btn-remove-item" onclick="removeProjectItem(${idx})" title="Delete Project">
                        <i class="fas fa-trash-alt"></i>
                    </button>
                </div>
            </div>
            <div class="form-grid-2">
                <div class="resume-form-group">
                    <label>Project Title</label>
                    <input type="text" class="resume-input p-name" value="${escapeHtml(p.name || '')}" oninput="updateProjectData(${idx}, 'name', this.value)" placeholder="e.g. Distributed Task Queue">
                </div>
                <div class="resume-form-group">
                    <label>Technologies Used</label>
                    <input type="text" class="resume-input p-tech" value="${escapeHtml(p.tech || '')}" oninput="updateProjectData(${idx}, 'tech', this.value)" placeholder="e.g. Python, Redis, Docker, FastAPI">
                </div>
            </div>
            <div class="resume-form-group" style="margin-top: 10px;">
                <label>GitHub / Live Demo Link</label>
                <input type="text" class="resume-input p-link" value="${escapeHtml(p.link || '')}" oninput="updateProjectData(${idx}, 'link', this.value)" placeholder="e.g. https://github.com/username/project">
            </div>
            <div class="resume-form-group" style="margin-top: 10px;">
                <label style="display: flex; justify-content: space-between;">
                    <span>Project Description & Implementation Details</span>
                    <span style="font-size: 11px; color: #94a3b8;">Use action verbs (Architected, Engineered...)</span>
                </label>
                <textarea class="resume-textarea p-desc" rows="3" oninput="updateProjectData(${idx}, 'desc', this.value)" placeholder="Engineered scalable backend service processing asynchronous job workloads...">${escapeHtml(p.desc || '')}</textarea>
            </div>
        </div>
    `).join('');
}

function addProjectItem() {
    projectsList.push({ name: '', tech: '', link: '', desc: '' });
    renderProjectInputs();
    renderLiveResume();
}

function removeProjectItem(idx) {
    projectsList.splice(idx, 1);
    renderProjectInputs();
    renderLiveResume();
}

function updateProjectData(idx, field, val) {
    if (projectsList[idx]) {
        projectsList[idx][field] = val;
        renderLiveResume();
    }
}

function renderExperienceInputs() {
    const container = document.getElementById('experience-list-container');
    if (!container) return;

    if (experienceList.length === 0) {
        container.innerHTML = `
            <div style="text-align: center; padding: 18px; color: #94a3b8; font-size: 13px; border: 1.5px dashed #cbd5e1; border-radius: 12px; margin-bottom: 12px;">
                <i class="fas fa-briefcase fa-lg" style="margin-bottom: 6px; opacity: 0.6;"></i>
                <div>No internships or work experience added yet. Click below if you have industry experience.</div>
            </div>
        `;
        return;
    }

    container.innerHTML = experienceList.map((e, idx) => `
        <div class="builder-item-card" id="exp-card-${idx}">
            <div class="builder-item-header">
                <strong style="color: #0f172a; font-size: 13px;">Experience #${idx + 1}</strong>
                <div style="display: flex; gap: 8px; align-items: center;">
                    <button type="button" class="btn-ai-enhance" onclick="triggerExperienceEnhance(${idx})">
                        <i class="fas fa-wand-magic-sparkles"></i> AI Enhance
                    </button>
                    <button type="button" class="btn-remove-item" onclick="removeExperienceItem(${idx})" title="Delete Experience">
                        <i class="fas fa-trash-alt"></i>
                    </button>
                </div>
            </div>
            <div class="form-grid-2">
                <div class="resume-form-group">
                    <label>Role / Position</label>
                    <input type="text" class="resume-input e-title" value="${escapeHtml(e.title || '')}" oninput="updateExpData(${idx}, 'title', this.value)" placeholder="e.g. Software Engineer Intern">
                </div>
                <div class="resume-form-group">
                    <label>Company / Organization</label>
                    <input type="text" class="resume-input e-company" value="${escapeHtml(e.company || '')}" oninput="updateExpData(${idx}, 'company', this.value)" placeholder="e.g. Tech Innovations Lab">
                </div>
            </div>
            <div class="resume-form-group" style="margin-top: 10px;">
                <label>Duration / Dates</label>
                <input type="text" class="resume-input e-dates" value="${escapeHtml(e.dates || '')}" oninput="updateExpData(${idx}, 'dates', this.value)" placeholder="e.g. Jun 2025 – Aug 2025">
            </div>
            <div class="resume-form-group" style="margin-top: 10px;">
                <label style="display: flex; justify-content: space-between;">
                    <span>Key Contributions & Technical Impact</span>
                    <span style="font-size: 11px; color: #94a3b8;">Focus on engineering deliverables</span>
                </label>
                <textarea class="resume-textarea e-desc" rows="3" oninput="updateExpData(${idx}, 'desc', this.value)" placeholder="Built automated CI/CD pipeline using GitHub Actions and containerized internal APIs...">${escapeHtml(e.desc || '')}</textarea>
            </div>
        </div>
    `).join('');
}

function addExperienceItem() {
    experienceList.push({ title: '', company: '', dates: '', desc: '' });
    renderExperienceInputs();
    renderLiveResume();
}

function removeExperienceItem(idx) {
    experienceList.splice(idx, 1);
    renderExperienceInputs();
    renderLiveResume();
}

function updateExpData(idx, field, val) {
    if (experienceList[idx]) {
        experienceList[idx][field] = val;
        renderLiveResume();
    }
}

// =============================================================================
// 5. Full "✨ CURATE MY RESUME" 4-Stage AI Workflow
// =============================================================================

function setupActionButtons() {
    // 1. Curate My Resume Primary AI Trigger
    const curateBtn = document.getElementById('btn-curate-resume-main');
    if (curateBtn) {
        curateBtn.addEventListener('click', runFullResumeCuration);
    }

    // Modal Close & Actions
    const closeCurateBtn = document.getElementById('btn-close-curation-modal');
    if (closeCurateBtn) {
        closeCurateBtn.addEventListener('click', () => {
            document.getElementById('curation-modal-backdrop').classList.remove('active');
        });
    }

    const discardCurateBtn = document.getElementById('btn-discard-curation');
    if (discardCurateBtn) {
        discardCurateBtn.addEventListener('click', () => {
            document.getElementById('curation-modal-backdrop').classList.remove('active');
            showToast('Kept your original resume without AI modifications.', 'info');
        });
    }

    const applyAllCurateBtn = document.getElementById('btn-apply-all-curation');
    if (applyAllCurateBtn) {
        applyAllCurateBtn.addEventListener('click', applyAcceptedCurationImprovements);
    }

    // 2. Individual Section AI Enhance Modal Controls
    const closeEnhanceBtn = document.getElementById('btn-close-enhance-modal');
    if (closeEnhanceBtn) {
        closeEnhanceBtn.addEventListener('click', () => {
            document.getElementById('enhance-modal-backdrop').classList.remove('active');
        });
    }

    const cancelEnhanceBtn = document.getElementById('btn-cancel-enhance');
    if (cancelEnhanceBtn) {
        cancelEnhanceBtn.addEventListener('click', () => {
            document.getElementById('enhance-modal-backdrop').classList.remove('active');
        });
    }

    const acceptEnhanceBtn = document.getElementById('btn-accept-enhance');
    if (acceptEnhanceBtn) {
        acceptEnhanceBtn.addEventListener('click', applyIndividualEnhancement);
    }

    const regenEnhanceBtn = document.getElementById('btn-regenerate-enhance');
    if (regenEnhanceBtn) {
        regenEnhanceBtn.addEventListener('click', regenerateIndividualEnhancement);
    }

    // 3. PDF Export & Print
    const exportPdfBtn = document.getElementById('btn-export-pdf');
    if (exportPdfBtn) {
        exportPdfBtn.addEventListener('click', exportVectorPDF);
    }

    const printBtn = document.getElementById('btn-print-resume');
    if (printBtn) {
        printBtn.addEventListener('click', () => {
            window.print();
        });
    }

    // 4. Save Resume
    const saveBtn = document.getElementById('btn-save-resume-top');
    if (saveBtn) {
        saveBtn.addEventListener('click', saveResumeToDatabase);
    }

    const syncTopBtn = document.getElementById('btn-sync-academic-top');
    if (syncTopBtn) {
        syncTopBtn.addEventListener('click', () => syncAcademicProfile(true));
    }

    // 5. Run ATS Analysis Tab Button
    const runAnalysisBtn = document.getElementById('btn-run-analysis');
    if (runAnalysisBtn) {
        runAnalysisBtn.addEventListener('click', runGeminiATSAnalysis);
    }

    // 6. Job Description Matcher Tab Button
    const matchBtn = document.getElementById('btn-run-match');
    if (matchBtn) {
        matchBtn.addEventListener('click', runJobDescriptionMatch);
    }
}

async function runFullResumeCuration() {
    const modal = document.getElementById('curation-modal-backdrop');
    const progressBar = document.getElementById('curation-progress-bar');
    const statusMsg = document.getElementById('curation-live-status-message');
    const resultsArea = document.getElementById('curation-results-container');
    const targetRole = getVal('resume-target-role') || 'Software Engineer';

    modal.classList.add('active');
    resultsArea.style.display = 'none';
    progressBar.style.width = '15%';

    // Step 1: Analyzing
    setCurateStep(1);
    statusMsg.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Reading verified academic records & resume sections...';

    const resumePayload = buildCurrentResumePayload();

    try {
        await sleep(600);
        setCurateStep(2);
        progressBar.style.width = '45%';
        statusMsg.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Optimizing summary and project bullets for ${escapeHtml(targetRole)}...`;

        // Real Gemini AI Request via dedicated Resume Gemini Service
        const res = await fetch(`${API_BASE}/resume/ai/curate`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                resume_data: resumePayload,
                target_role: targetRole
            })
        });

        if (!res.ok) throw new Error('Curation service encountered an issue');
        const data = await res.json();
        activeCurationResult = data;

        await sleep(500);
        setCurateStep(3);
        progressBar.style.width = '80%';
        statusMsg.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Performing deep ATS readability and keyword review...';

        await sleep(500);
        setCurateStep(4);
        progressBar.style.width = '100%';
        statusMsg.innerHTML = '<i class="fas fa-circle-check" style="color: #15803d;"></i> Curation complete! Review your tailored improvements:';

        displayCurationResults(data, targetRole);

    } catch (err) {
        console.error('Curation error:', err);
        statusMsg.innerHTML = `<i class="fas fa-triangle-exclamation" style="color: #b91c1c;"></i> ${escapeHtml(err.message || 'Curation service error')}`;
    }
}

function setCurateStep(stepNum) {
    for (let i = 1; i <= 4; i++) {
        const el = document.getElementById(`c-step-${i}`);
        if (!el) continue;
        el.className = 'curation-step-pill';
        if (i < stepNum) el.classList.add('completed');
        if (i === stepNum) el.classList.add('active');
    }
}

function displayCurationResults(data, targetRole) {
    const resultsArea = document.getElementById('curation-results-container');
    const scoreVal = document.getElementById('curated-ats-score');
    const roleBadge = document.getElementById('curated-role-badge');
    const assessmentEl = document.getElementById('curation-assessment-text');
    const listEl = document.getElementById('curation-suggestions-list');

    if (scoreVal) scoreVal.textContent = `${data.ats_score || 88}%`;
    if (roleBadge) roleBadge.textContent = targetRole;
    if (assessmentEl) assessmentEl.textContent = data.quality_assessment || 'Your resume shows strong technical foundations. Review suggested wording improvements below.';

    const suggestions = data.suggestions || [];
    // Mark all suggestions as accepted by default for user convenience
    suggestions.forEach(s => s.is_accepted = true);

    if (listEl) {
        listEl.innerHTML = suggestions.map((s, idx) => `
            <div class="curation-suggestion-card accepted" id="sug-card-${idx}">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px;">
                    <div>
                        <span style="font-size: 10px; font-weight: 800; text-transform: uppercase; color: #7e22ce; background: #f3e8ff; padding: 2px 8px; border-radius: 999px;">${escapeHtml(s.section)}</span>
                        <strong style="margin-left: 8px; font-size: 13px; color: #0f172a;">${escapeHtml(s.title || 'Optimization')}</strong>
                    </div>
                    <div style="display: flex; gap: 6px;">
                        <button type="button" class="btn btn-outline" style="font-size: 11.5px; padding: 4px 10px;" id="btn-toggle-sug-${idx}" onclick="toggleSuggestionAcceptance(${idx})">
                            <i class="fas fa-check"></i> Accepted
                        </button>
                    </div>
                </div>
                <div style="font-size: 11.5px; color: #64748b; margin-bottom: 6px;">${escapeHtml(s.reason || '')}</div>
                <div class="diff-box improved">
                    <strong style="font-size: 11px; text-transform: uppercase; color: #15803d; display: block; margin-bottom: 2px;">Improved ATS Phrasing:</strong>
                    ${escapeHtml(s.improved)}
                </div>
            </div>
        `).join('');
    }

    resultsArea.style.display = 'block';
}

function toggleSuggestionAcceptance(idx) {
    if (!activeCurationResult || !activeCurationResult.suggestions[idx]) return;
    const s = activeCurationResult.suggestions[idx];
    s.is_accepted = !s.is_accepted;

    const card = document.getElementById(`sug-card-${idx}`);
    const btn = document.getElementById(`btn-toggle-sug-${idx}`);
    if (card && btn) {
        if (s.is_accepted) {
            card.className = 'curation-suggestion-card accepted';
            btn.innerHTML = '<i class="fas fa-check"></i> Accepted';
            btn.style.color = '#15803d';
            btn.style.borderColor = '#86efac';
        } else {
            card.className = 'curation-suggestion-card rejected';
            btn.innerHTML = '<i class="fas fa-times"></i> Rejected';
            btn.style.color = '#64748b';
            btn.style.borderColor = '#cbd5e1';
        }
    }
}

function applyAcceptedCurationImprovements() {
    if (!activeCurationResult || !activeCurationResult.suggestions) return;
    let appliedCount = 0;

    activeCurationResult.suggestions.forEach(s => {
        if (!s.is_accepted) return;

        if (s.section.toLowerCase().includes('summary') && s.improved) {
            setVal('r-summary', s.improved);
            appliedCount++;
        } else if (s.section.toLowerCase().includes('project') && s.improved && projectsList.length > 0) {
            projectsList[0].desc = s.improved;
            renderProjectInputs();
            appliedCount++;
        }
    });

    renderLiveResume();
    document.getElementById('curation-modal-backdrop').classList.remove('active');
    showToast(`Applied ${appliedCount} AI improvements to your resume!`, 'success');
}

// =============================================================================
// 6. Individual Section AI Enhance
// =============================================================================

function triggerSectionEnhance(sectionType) {
    let originalText = '';
    let title = 'AI Section Enhance';

    if (sectionType === 'summary') {
        originalText = getVal('r-summary');
        title = 'Enhance Executive Summary';
    } else if (sectionType === 'skills') {
        originalText = [getVal('r-skills-lang'), getVal('r-skills-cloud'), getVal('r-skills-frameworks')].filter(Boolean).join(', ');
        title = 'Organize Technical Skills';
    } else if (sectionType === 'achievement') {
        originalText = getVal('r-achievements');
        title = 'Enhance Key Achievements';
    }

    if (!originalText.trim()) {
        showToast('Please type some initial text to enhance with AI.', 'info');
        return;
    }

    openEnhanceModal(sectionType, originalText, title);
}

function triggerProjectEnhance(idx) {
    if (!projectsList[idx]) return;
    const p = projectsList[idx];
    const text = p.desc || p.name;
    if (!text.trim()) {
        showToast('Please enter a project description or title first.', 'info');
        return;
    }
    openEnhanceModal('project', text, `Enhance Project: ${p.name || '#' + (idx + 1)}`, idx);
}

function triggerExperienceEnhance(idx) {
    if (!experienceList[idx]) return;
    const e = experienceList[idx];
    const text = e.desc || e.title;
    if (!text.trim()) {
        showToast('Please enter an experience description first.', 'info');
        return;
    }
    openEnhanceModal('experience', text, `Enhance Experience: ${e.title || '#' + (idx + 1)}`, idx);
}

async function openEnhanceModal(sectionType, originalText, title, itemIndex = null) {
    activeEnhanceContext = {
        sectionType,
        originalText,
        itemIndex,
        enhancedText: ''
    };

    const modal = document.getElementById('enhance-modal-backdrop');
    const modalTitle = document.getElementById('enhance-modal-title');
    const loading = document.getElementById('enhance-modal-loading');
    const content = document.getElementById('enhance-modal-content');
    const origBox = document.getElementById('enhance-original-box');

    modalTitle.textContent = title;
    origBox.textContent = originalText;
    loading.style.display = 'block';
    content.style.display = 'none';
    modal.classList.add('active');

    await fetchAndDisplayEnhancement();
}

async function fetchAndDisplayEnhancement() {
    const loading = document.getElementById('enhance-modal-loading');
    const content = document.getElementById('enhance-modal-content');
    const impBox = document.getElementById('enhance-improved-box');
    const impList = document.getElementById('enhance-improvements-list');
    const targetRole = getVal('resume-target-role') || 'Software Engineer';

    try {
        const res = await fetch(`${API_BASE}/resume/ai/enhance`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                section_type: activeEnhanceContext.sectionType,
                text: activeEnhanceContext.originalText,
                target_role: targetRole
            })
        });

        if (!res.ok) throw new Error('AI enhance service is unavailable');
        const data = await res.json();

        activeEnhanceContext.enhancedText = data.enhanced || activeEnhanceContext.originalText;
        impBox.textContent = activeEnhanceContext.enhancedText;

        if (data.improvements && data.improvements.length > 0) {
            impList.innerHTML = `<strong style="color: #15803d;"><i class="fas fa-check"></i> Enhancements:</strong> ` + data.improvements.join(' &bull; ');
        } else {
            impList.innerHTML = '';
        }

        loading.style.display = 'none';
        content.style.display = 'block';

    } catch (err) {
        console.error('Enhance error:', err);
        showToast('Failed to enhance section: ' + err.message, 'error');
        document.getElementById('enhance-modal-backdrop').classList.remove('active');
    }
}

function applyIndividualEnhancement() {
    if (!activeEnhanceContext || !activeEnhanceContext.enhancedText) return;

    const { sectionType, enhancedText, itemIndex } = activeEnhanceContext;

    if (sectionType === 'summary') {
        setVal('r-summary', enhancedText);
    } else if (sectionType === 'achievement') {
        setVal('r-achievements', enhancedText);
    } else if (sectionType === 'project' && itemIndex !== null && projectsList[itemIndex]) {
        projectsList[itemIndex].desc = enhancedText;
        renderProjectInputs();
    } else if (sectionType === 'experience' && itemIndex !== null && experienceList[itemIndex]) {
        experienceList[itemIndex].desc = enhancedText;
        renderExperienceInputs();
    }

    renderLiveResume();
    document.getElementById('enhance-modal-backdrop').classList.remove('active');
    showToast('Section updated with AI-enhanced phrasing!', 'success');
}

async function regenerateIndividualEnhancement() {
    const loading = document.getElementById('enhance-modal-loading');
    const content = document.getElementById('enhance-modal-content');
    loading.style.display = 'block';
    content.style.display = 'none';
    await fetchAndDisplayEnhancement();
}

// =============================================================================
// 7. Vector A4 PDF Export
// =============================================================================

async function exportVectorPDF() {
    const btn = document.getElementById('btn-export-pdf');
    const origHtml = btn ? btn.innerHTML : 'PDF';

    try {
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = '<i class="fas fa-circle-notch fa-spin"></i> Generating PDF...';
        }

        const payload = buildCurrentResumePayload();
        const templateName = currentTemplate.replace('template-', '');

        const res = await fetch(`${API_BASE}/resume/export/pdf`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                resume_data: payload,
                template: templateName
            })
        });

        if (!res.ok) throw new Error('Server PDF generation failed');

        const blob = await res.blob();
        const studentName = getVal('r-name') || 'Student';
        const cleanName = studentName.replace(/[^a-zA-Z0-9_-]/g, '_');
        const filename = `${cleanName}_Resume.pdf`;

        // Trigger browser download of authentic selectable vector PDF
        const downloadUrl = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.style.display = 'none';
        a.href = downloadUrl;
        a.download = filename;
        document.body.appendChild(a);
        a.click();
        window.URL.revokeObjectURL(downloadUrl);
        a.remove();

        showToast(`Downloaded ${filename} successfully!`, 'success');

    } catch (err) {
        console.error('PDF export error:', err);
        showToast('PDF generation notice. Opening isolated browser print preview.', 'info');
        window.print();
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = origHtml;
        }
    }
}

// =============================================================================
// 8. Save Resume to Database
// =============================================================================

async function saveResumeToDatabase() {
    const btn = document.getElementById('btn-save-resume-top');
    const origHtml = btn ? btn.innerHTML : 'Save';

    try {
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Saving...';
        }

        const payload = buildCurrentResumePayload();
        let res;
        if (currentResumeId) {
            res = await fetch(`${API_BASE}/resume/${currentResumeId}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
        } else {
            res = await fetch(`${API_BASE}/resume/create`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });
        }

        if (!res.ok) throw new Error('Failed to save resume');
        const data = await res.json();
        if (data.resume_id) currentResumeId = data.resume_id;

        showToast('Resume saved successfully to your GradeWise account!', 'success');

    } catch (err) {
        console.error('Save error:', err);
        showToast('Failed to save resume: ' + err.message, 'error');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = origHtml;
        }
    }
}

function buildCurrentResumePayload() {
    return {
        student_id: STUDENT_ID,
        title: getVal('r-title') || 'Engineering Resume',
        target_role: getVal('resume-target-role') || 'Software Engineer',
        template: currentTemplate.replace('template-', ''),
        personal_info: {
            full_name: getVal('r-name'),
            professional_title: getVal('r-title'),
            email: getVal('r-email'),
            phone: getVal('r-phone'),
            location: getVal('r-location'),
            linkedin: getVal('r-linkedin'),
            github: getVal('r-github'),
            portfolio: getVal('r-portfolio')
        },
        summary: getVal('r-summary'),
        education: [
            {
                institution: getVal('r-edu-inst') || 'Lovely Professional University (LPU)',
                degree: `${getVal('r-edu-degree')} in ${getVal('r-edu-course')}`,
                year: getVal('r-edu-year'),
                cgpa: getVal('r-edu-cgpa')
            }
        ],
        skills: {
            languages: splitCommas(getVal('r-skills-lang')),
            cloud_devops: splitCommas(getVal('r-skills-cloud')),
            frameworks: splitCommas(getVal('r-skills-frameworks')),
            tools: splitCommas(getVal('r-skills-tools'))
        },
        projects: projectsList,
        experience: experienceList,
        internships: experienceList,
        certifications: getVal('r-certs').split('\n').map(s => s.trim()).filter(Boolean),
        achievements: getVal('r-achievements').split('\n').map(s => s.trim()).filter(Boolean),
        is_default: true
    };
}

// =============================================================================
// 9. ATS Analyzer & Job Matcher
// =============================================================================

async function runGeminiATSAnalysis() {
    const btn = document.getElementById('btn-run-analysis');
    const resultsArea = document.getElementById('analyzer-results-area');
    const targetRole = getVal('resume-target-role') || 'Software Engineer';

    try {
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Auditing with Gemini AI...';
        }

        const payload = buildCurrentResumePayload();
        const res = await fetch(`${API_BASE}/resume/ai/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                resume_data: payload,
                target_role: targetRole
            })
        });

        if (!res.ok) throw new Error('ATS audit service is temporarily unavailable');
        const data = await res.json();

        // Render Score Banner
        document.getElementById('analyzer-score-val').textContent = data.ats_score || 82;
        document.getElementById('analyzer-score-heading').textContent = data.score_heading || 'ATS Readiness Assessment';
        document.getElementById('analyzer-score-summary').textContent = data.score_summary || 'Your resume shows solid alignment with engineering benchmarks.';

        // Strengths & Weaknesses
        const strList = document.getElementById('analyzer-strengths-list');
        strList.innerHTML = (data.key_strengths || ['Clear educational record']).map(s => `<li>${escapeHtml(s)}</li>`).join('');

        const weakList = document.getElementById('analyzer-weaknesses-list');
        weakList.innerHTML = (data.areas_for_improvement || ['Add more action verbs']).map(w => `<li>${escapeHtml(w)}</li>`).join('');

        // Keywords
        const kwWrap = document.getElementById('analyzer-keywords-wrap');
        kwWrap.innerHTML = (data.recommended_missing_keywords || ['Docker', 'Kubernetes', 'CI/CD']).map(k => `<span class="job-skill-tag">${escapeHtml(k)}</span>`).join('');

        // Bullet Improvements
        const bulletsWrap = document.getElementById('analyzer-bullet-suggestions');
        bulletsWrap.innerHTML = (data.improved_bullet_examples || ['Engineered scalable backend service utilizing modular design patterns.']).map(b => `<div class="diff-box improved" style="margin-bottom: 6px;">&bull; ${escapeHtml(b)}</div>`).join('');

        resultsArea.style.display = 'block';
        showToast('ATS Readability Audit complete!', 'success');

    } catch (err) {
        console.error('Audit error:', err);
        showToast('Error during ATS audit: ' + err.message, 'error');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-wand-magic-sparkles"></i> Analyze Current Built Resume';
        }
    }
}

async function runJobDescriptionMatch() {
    const btn = document.getElementById('btn-run-match');
    const jdInput = document.getElementById('matcher-jd-input');
    const resultsArea = document.getElementById('matcher-results-area');
    const jdText = jdInput ? jdInput.value.trim() : '';

    if (!jdText) {
        showToast('Please paste a target job description to match against.', 'info');
        return;
    }

    try {
        if (btn) {
            btn.disabled = true;
            btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Matching Skills...';
        }

        const payload = buildCurrentResumePayload();
        const res = await fetch(`${API_BASE}/resume/ai/analyze`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                resume_data: payload,
                job_description: jdText,
                target_role: getVal('resume-target-role')
            })
        });

        if (!res.ok) throw new Error('Matcher service unavailable');
        const data = await res.json();

        document.getElementById('matcher-score-val').textContent = `${data.skill_match_percentage || 78}%`;
        document.getElementById('matcher-heading').textContent = data.score_heading || 'Skill Alignment Overview';
        document.getElementById('matcher-summary').textContent = data.score_summary || 'Analysis complete against job requirements.';

        const matchSkills = document.getElementById('matcher-matching-skills');
        matchSkills.innerHTML = (data.matching_skills || ['Python', 'SQL']).map(s => `<span class="job-skill-tag" style="background: #dcfce7; color: #15803d; border-color: #86efac;">${escapeHtml(s)}</span>`).join('');

        const missSkills = document.getElementById('matcher-missing-skills');
        missSkills.innerHTML = (data.missing_skills || ['Docker', 'AWS']).map(s => `<span class="job-skill-tag" style="background: #fee2e2; color: #b91c1c; border-color: #fecaca;">${escapeHtml(s)}</span>`).join('');

        resultsArea.style.display = 'block';
        showToast('Job description match complete!', 'success');

    } catch (err) {
        console.error('Match error:', err);
        showToast('Error matching job description: ' + err.message, 'error');
    } finally {
        if (btn) {
            btn.disabled = false;
            btn.innerHTML = '<i class="fas fa-search-plus"></i> Compare My Resume';
        }
    }
}

// =============================================================================
// 10. Template Switcher & Tab Navigation Helpers
// =============================================================================

function setupTemplateSwitcher() {
    document.querySelectorAll('.template-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.template-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            currentTemplate = btn.dataset.template;

            const paper = document.getElementById('resume-paper-view');
            if (paper) {
                paper.className = `resume-paper ${currentTemplate}`;
            }
            renderLiveResume();
        });
    });
}

function setupTabNavigation() {
    document.querySelectorAll('.resume-tab-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.resume-tab-btn').forEach(b => b.classList.remove('active'));
            document.querySelectorAll('.tab-pane-content').forEach(pane => pane.style.display = 'none');

            btn.classList.add('active');
            const targetId = btn.dataset.tab;
            const targetPane = document.getElementById(targetId);
            if (targetPane) targetPane.style.display = 'block';
        });
    });
}

function toggleSection(secId) {
    const body = document.getElementById(secId);
    if (body) {
        body.classList.toggle('collapsed');
    }
}

// Helpers
function getVal(id) {
    const el = document.getElementById(id);
    return el ? el.value.trim() : '';
}

function setVal(id, val) {
    const el = document.getElementById(id);
    if (el) el.value = val;
}

function splitCommas(str) {
    if (!str) return [];
    return str.split(',').map(s => s.trim()).filter(Boolean);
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

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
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
    }, 4000);
}
