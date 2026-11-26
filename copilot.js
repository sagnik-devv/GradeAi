/**
 * GradeWise AI — Academic Copilot & Smart Study Planner
 * Production Frontend Engine connected to Flask Backend, SQLite DB, Scikit-Learn ML, and Google Gemini.
 * Features:
 * - Current Semester & Career Role Onboarding Flow
 * - Previous Semesters' SGPA Collection & Live GradeWise AI
 * - High-Credit & Career-Weighted Timetable Generation
 * - Official Academic Report PDF Export (jsPDF)
 * - Gemini API Connected Chatbot with 3 Questions/Day Token Limit
 */

document.addEventListener("DOMContentLoaded", () => {
    // Current Year footer
    const curYear = document.getElementById("current-year");
    if (curYear) curYear.textContent = new Date().getFullYear();

    const API_BASE = window.location.protocol.startsWith("http") ? `${window.location.origin}/api` : "http://127.0.0.1:5001/api";

    const syncChannel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("gradewise_academic_sync") : null;

    // Standard credit weights for LPU B.Tech CSE (Physics cycle Sem 2 is 27.0 cr)
    const SEMESTER_CREDITS = { 1: 18.0, 2: 27.0, 3: 25.0, 4: 25.0 };

    // ==========================================
    // Application State
    // ==========================================
    const state = {
        profile: null,
        currentSemester: 3,
        careerRole: "Full Stack Software Engineer",
        currentCgpa: 0.0,
        targetCgpa: 9.0,
        totalCredits: 0.0,
        calendarDays: [],
        tasks: [],
        activeDayFilter: "all",
        activeStatusFilter: "all",
        missedTasks: [],
        insights: [],
        tokensLeft: 3,
        dailyLimit: 3,
        isChatSending: false,
        onboardingPrevSgpas: {}, // dynamically fetched from database & previous semester marksheets
        selectedCertDomain: "Full Stack Software Engineer",
        certifications: [],
        activeCertLevel: "all"
    };

    // ==========================================
    // DOM Elements
    // ==========================================
    // KPI Cards
    const elKpiCgpa = document.getElementById("kpi-current-cgpa");
    const elKpiTarget = document.getElementById("kpi-target-cgpa");
    const elKpiHealth = document.getElementById("kpi-health-score");
    const elKpiHealthStatus = document.getElementById("kpi-health-status");
    const elKpiHours = document.getElementById("kpi-study-hours");
    const elKpiGoal = document.getElementById("kpi-study-goal");
    const elKpiStreak = document.getElementById("kpi-streak-days");
    const elKpiStreakSub = document.getElementById("kpi-streak-sub");

    // Academic Journey Control Strip
    const elJourneySemBadge = document.getElementById("journey-sem-badge");
    const elJourneyRoleBadge = document.getElementById("journey-role-badge");
    const btnOpenOnboarding = document.getElementById("open-onboarding-btn");
    const btnDownloadAcademicReport = document.getElementById("download-academic-report-btn");

    // Onboarding Wizard Modal
    const modalOnboarding = document.getElementById("onboarding-modal");
    const btnCloseOnboarding = document.getElementById("close-onboarding-modal");
    const prevSemContainer = document.getElementById("prev-semesters-inputs-container");
    const previewCgpaEl = document.getElementById("preview-calculated-cgpa");
    const btnWizardSaveGenerate = document.getElementById("wizard-save-generate-btn");
    const btnWizardDownloadPdf = document.getElementById("wizard-download-pdf-btn");

    // Impossible CGPA Popup Modal (When required SGPA/CGPA > 10.0)
    const modalImpossibleCgpa = document.getElementById("impossible-cgpa-modal");
    const elImpossibleMsg = document.getElementById("impossible-cgpa-msg");
    const elImpossibleCurrentCgpa = document.getElementById("impossible-current-cgpa");
    const elImpossibleTotalCredits = document.getElementById("impossible-total-credits");
    const elImpossibleMaxCgpa = document.getElementById("impossible-max-cgpa");
    const btnImpossibleDismiss = document.getElementById("impossible-dismiss-btn");
    const btnImpossibleAdjustMax = document.getElementById("impossible-adjust-max-btn");

    // Adaptive Engine Banner
    const elAdaptiveBanner = document.getElementById("adaptive-engine-banner");
    const elAdaptiveCount = document.getElementById("adaptive-alert-count");
    const elAdaptiveTitle = document.getElementById("adaptive-alert-title");
    const elAdaptiveDesc = document.getElementById("adaptive-alert-desc");
    const btnRebalance = document.getElementById("rebalance-schedule-btn");
    const elRebalanceOverlay = document.getElementById("rebalance-sim-overlay");
    const elSimStepText = document.getElementById("sim-step-text");
    const elSimSubtext = document.getElementById("sim-subtext");

    // Target CGPA Tracker
    const elTargetInput = document.getElementById("target-cgpa-input");
    const elTargetDisplay = document.getElementById("target-cgpa-display");
    const elTargetCurrentLabel = document.getElementById("target-current-label");
    const elRequiredSgpaDisplay = document.getElementById("required-sgpa-display");
    const elFeasibilityBadge = document.getElementById("feasibility-badge");

    // Study Planner
    const elWeeklyStrip = document.getElementById("weekly-calendar-strip");
    const elTasksContainer = document.getElementById("tasks-container");
    const btnAddTask = document.getElementById("add-task-btn");
    const modalAddTask = document.getElementById("add-task-modal");
    const formAddTask = document.getElementById("add-task-form");
    const selectTaskSubject = document.getElementById("new-task-subject");


    // Domain Certifications & Recommended Courses
    const elCertsGrid = document.getElementById("certifications-grid");
    const elCertsCountBadge = document.getElementById("certs-count-badge");
    const elActiveDomainName = document.getElementById("active-domain-name");
    const elDomainSwitcherBar = document.getElementById("domain-switcher-bar");
    const elCertLevelFilters = document.getElementById("cert-level-filters");

    // Chatbot & Floating Widget
    const popupChatWindow = document.getElementById("chatbot-popup-window");
    const btnChatTrigger = document.getElementById("chatbot-floating-trigger");
    const btnChatClose = document.getElementById("chat-close-btn");
    const elChatTriggerTokensCount = document.getElementById("chat-trigger-tokens-count");
    const navCopilotPill = document.querySelector(".nav-pill-copilot");
    const elChatMessages = document.getElementById("chat-messages-body");
    const elChatInput = document.getElementById("chat-user-input");
    const btnChatSend = document.getElementById("chat-send-btn");
    const btnChatReset = document.getElementById("chat-reset-btn");
    const elChatTokensCount = document.getElementById("chat-tokens-count");
    const elChatTokensPill = document.getElementById("chat-tokens-pill");
    const elChatTokensExhaustedBanner = document.getElementById("chat-tokens-exhausted-banner");
    const elToastContainer = document.getElementById("toast-container");

    // ==========================================
    // Utilities
    // ==========================================
    async function apiFetch(endpoint, options = {}) {
        const url = `${API_BASE}${endpoint}`;
        try {
            const res = await fetch(url, {
                headers: { "Content-Type": "application/json" },
                ...options
            });
            if (!res.ok) {
                const errData = await res.json().catch(() => ({}));
                throw new Error(errData.error || errData.message || `HTTP ${res.status}: ${res.statusText}`);
            }
            return await res.json();
        } catch (err) {
            console.error(`API Error on ${endpoint}:`, err);
            throw err;
        }
    }

    function showToast(title, message, type = "info") {
        if (!elToastContainer) return;
        const toast = document.createElement("div");
        toast.className = `copilot-toast ${type}`;
        const iconClass = type === "success" ? "fa-circle-check" : type === "warning" ? "fa-triangle-exclamation" : "fa-circle-info";
        toast.innerHTML = `
            <i class="fas ${iconClass}"></i>
            <div style="flex: 1;">
                <div style="font-weight: 800; font-size: 13px;">${title}</div>
                <div style="font-size: 12px; color: var(--color-silver);">${message}</div>
            </div>
            <button style="background: none; border: none; cursor: pointer; color: var(--color-silver);" onclick="this.parentElement.remove()">&times;</button>
        `;
        elToastContainer.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = "0";
            toast.style.transform = "translateX(20px)";
            setTimeout(() => toast.remove(), 300);
        }, 4000);
    }

    function escapeHtml(text) {
        const div = document.createElement("div");
        div.textContent = text;
        return div.innerHTML;
    }

    function parseMarkdown(md) {
        if (!md) return "";
        let html = escapeHtml(md);

        // Bold
        html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
        // Inline code
        html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
        // Headers ###
        html = html.replace(/^### (.*$)/gim, '<h5 style="margin: 10px 0 4px 0; color: var(--color-almost-black);">$1</h5>');
        html = html.replace(/^## (.*$)/gim, '<h4 style="margin: 12px 0 6px 0; color: var(--color-almost-black);">$1</h4>');

        // Lists
        const lines = html.split("\n");
        let inList = false;
        let processedLines = [];

        for (let line of lines) {
            const trimmed = line.trim();
            if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
                if (!inList) {
                    processedLines.push('<ul style="margin: 6px 0; padding-left: 20px;">');
                    inList = true;
                }
                processedLines.push(`<li>${trimmed.substring(2)}</li>`);
            } else if (/^\d+\.\s/.test(trimmed)) {
                if (!inList) {
                    processedLines.push('<ol style="margin: 6px 0; padding-left: 20px;">');
                    inList = true;
                }
                processedLines.push(`<li>${trimmed.replace(/^\d+\.\s/, "")}</li>`);
            } else {
                if (inList) {
                    processedLines.push("</ul>");
                    inList = false;
                }
                if (trimmed) {
                    processedLines.push(`<p style="margin: 6px 0;">${trimmed}</p>`);
                }
            }
        }
        if (inList) processedLines.push("</ul>");
        return processedLines.join("");
    }

    // ==========================================
    // 1. Academic Profile & Dynamic Previous Semester Data Fetching
    // ==========================================

    // Dynamic calculator for Sem 1 marks from localStorage
    function calculateSem1SgpaFromMarks(marks) {
        if (!marks || typeof marks !== "object") return 0.0;
        const subjects = [
            { code: "MTH165", credits: 4, comps: ["att", "ca", "mid", "objend", "thend"], max: 100 },
            { code: "INT108", credits: 4, comps: ["att", "ca", "end"], max: 100 },
            { code: "CSE111", credits: 2, comps: ["att", "ca", "end"], max: 100 },
            { code: "CSE326", credits: 2, comps: ["att", "ca", "end"], max: 100 },
            { code: "ECE249", credits: 3, comps: ["att", "ca", "mid", "objend", "thend"], max: 100 },
            { code: "CHE110", credits: 2, comps: ["att", "ca", "mid", "end"], max: 100 },
            { code: "ECE279", credits: 1, comps: ["att", "ca", "end"], max: 100 }
        ];
        let totalPts = 0;
        let totalCr = 0;
        let hasAny = false;
        subjects.forEach(sub => {
            let subTotal = 0;
            sub.comps.forEach(c => {
                const val = parseFloat(marks[`sem1_${sub.code}_${c}`]) || 0;
                if (val > 0) hasAny = true;
                subTotal += val;
            });
            const pct = (subTotal / sub.max) * 100;
            let pts = 0;
            if (pct >= 90) pts = 10;
            else if (pct >= 80) pts = 9;
            else if (pct >= 70) pts = 8;
            else if (pct >= 60) pts = 7;
            else if (pct >= 50) pts = 6;
            else if (pct >= 40) pts = 5;
            totalPts += pts * sub.credits;
            totalCr += sub.credits;
        });
        return hasAny && totalCr > 0 ? parseFloat((totalPts / totalCr).toFixed(2)) : 0.0;
    }

    // Dynamic calculator for Sem 2 marks from localStorage
    function calculateSem2SgpaFromMarks(marks) {
        if (!marks || typeof marks !== "object") return 0.0;
        const subjects = [
            { code: "MTH166", credits: 4, comps: ["att", "ca", "mid", "end"], max: 100 },
            { code: "CSE101", credits: 4, comps: ["att", "ca", "end"], max: 100 },
            { code: "INT306", credits: 4, comps: ["att", "ca", "end"], max: 100 },
            { code: "CSE121", credits: 2, comps: ["att", "ca", "end"], max: 100 },
            { code: "CSE320", credits: 3, comps: ["att", "ca", "mid", "end"], max: 100 },
            { code: "PEL", credits: 3, comps: ["att", "ca", "mid", "end"], max: 100 },
            { code: "PHY110", credits: 3, comps: ["att", "ca", "mid", "end"], max: 100 },
            { code: "MEC136", credits: 4, comps: ["att", "ca", "mid", "end"], max: 100 }
        ];
        let totalPts = 0;
        let totalCr = 0;
        let hasAny = false;
        subjects.forEach(sub => {
            let subTotal = 0;
            sub.comps.forEach(c => {
                const val = parseFloat(marks[`${sub.code}_${c}`]) || parseFloat(marks[`sem2_${sub.code}_${c}`]) || 0;
                if (val > 0) hasAny = true;
                subTotal += val;
            });
            const pct = (subTotal / sub.max) * 100;
            let pts = 0;
            if (pct >= 90) pts = 10;
            else if (pct >= 80) pts = 9;
            else if (pct >= 70) pts = 8;
            else if (pct >= 60) pts = 7;
            else if (pct >= 50) pts = 6;
            else if (pct >= 40) pts = 5;
            totalPts += pts * sub.credits;
            totalCr += sub.credits;
        });
        return hasAny && totalCr > 0 ? parseFloat((totalPts / totalCr).toFixed(2)) : 0.0;
    }

    function fetchPreviousSemestersData(targetSem) {
        // 1. Fetch from direct localStorage keys (sem1_sgpa, sem2_sgpa) - live from calculator pages
        for (let s = 1; s < targetSem; s++) {
            const raw = localStorage.getItem(`sem${s}_sgpa`);
            if (raw && !isNaN(parseFloat(raw)) && parseFloat(raw) > 0) {
                state.onboardingPrevSgpas[String(s)] = parseFloat(raw);
            }
        }

        // 2. Fetch from gradewise_profile in localStorage
        try {
            const prof = JSON.parse(localStorage.getItem("gradewise_profile")) || {};
            for (let s = 1; s < targetSem; s++) {
                if (state.onboardingPrevSgpas[String(s)] === undefined && prof[`sem${s}_sgpa`]) {
                    state.onboardingPrevSgpas[String(s)] = parseFloat(prof[`sem${s}_sgpa`]);
                }
            }
        } catch (e) {}

        // 3. Fetch from database profile if available
        if (state.profile && state.profile.semesters && state.profile.semesters.length > 0) {
            state.profile.semesters.forEach(s => {
                if (s.semester_number < targetSem && s.sgpa > 0) {
                    if (state.onboardingPrevSgpas[String(s.semester_number)] === undefined) {
                        state.onboardingPrevSgpas[String(s.semester_number)] = s.sgpa;
                    }
                }
            });
        }

        // 4. Calculate dynamically from raw subject marks if present in localStorage
        if (targetSem > 1 && state.onboardingPrevSgpas["1"] === undefined) {
            const sem1Marks = JSON.parse(localStorage.getItem("cgpa_data_sem1")) || null;
            if (sem1Marks) {
                const computed = calculateSem1SgpaFromMarks(sem1Marks);
                if (computed > 0) state.onboardingPrevSgpas["1"] = computed;
            }
        }
        if (targetSem > 2 && state.onboardingPrevSgpas["2"] === undefined) {
            const sem2Marks = JSON.parse(localStorage.getItem("cgpa_data")) || JSON.parse(localStorage.getItem("cgpa_data_sem2")) || null;
            if (sem2Marks) {
                const computed = calculateSem2SgpaFromMarks(sem2Marks);
                if (computed > 0) state.onboardingPrevSgpas["2"] = computed;
            }
        }

        // 5. Official recorded defaults if still undefined
        if (targetSem > 1 && state.onboardingPrevSgpas["1"] === undefined) {
            state.onboardingPrevSgpas["1"] = 7.44;
        }
        if (targetSem > 2 && state.onboardingPrevSgpas["2"] === undefined) {
            state.onboardingPrevSgpas["2"] = 6.80;
        }
    }

    function calculatePreviewCgpaDetails() {
        let totalWeighted = 0;
        let totalCr = 0;

        for (let s = 1; s < state.currentSemester; s++) {
            const sgpa = parseFloat(state.onboardingPrevSgpas[String(s)]) || 0;
            let cr = parseFloat(localStorage.getItem(`sem${s}_credits`));
            if (isNaN(cr) || cr <= 0) {
                cr = SEMESTER_CREDITS[s] || 25.0;
            }
            if (sgpa > 0) {
                totalWeighted += (sgpa * cr);
                totalCr += cr;
            }
        }

        const cgpa = totalCr > 0 ? parseFloat((totalWeighted / totalCr).toFixed(2)) : 0.0;
        return { cgpa, totalCredits: totalCr };
    }

    function updateAcademicHealthScore(cgpa, credits) {
        if (!elKpiHealth || !elKpiHealthStatus) return;
        if (cgpa <= 0) {
            elKpiHealth.innerHTML = `--<span style="font-size: 16px; color: var(--color-silver);">/100</span>`;
            elKpiHealthStatus.textContent = "Awaiting Grades";
            elKpiHealthStatus.style.color = "var(--color-silver)";
            return;
        }
        const cgpaPart = (cgpa / 10.0) * 80.0;
        const credPart = Math.min(20.0, ((credits || 45.0) / 40.0) * 20.0);
        const score = Math.round(cgpaPart + credPart);
        elKpiHealth.innerHTML = `${score}<span style="font-size: 16px; color: var(--color-silver);">/100</span>`;
        if (score >= 85) {
            elKpiHealthStatus.textContent = "Optimal Pace";
            elKpiHealthStatus.style.color = "var(--color-duo-green)";
        } else if (score >= 70) {
            elKpiHealthStatus.textContent = "Good Progress";
            elKpiHealthStatus.style.color = "var(--color-sky-blue)";
        } else {
            elKpiHealthStatus.textContent = "Attention Needed";
            elKpiHealthStatus.style.color = "#dc2626";
        }
    }

    let onboardDebounceTimer = null;
    function updateCgpaEverywhere(opts = {}) {
        const { cgpa, totalCredits } = calculatePreviewCgpaDetails();
        state.currentCgpa = cgpa;
        state.totalCredits = totalCredits;

        // 1. Modal Preview Element
        if (previewCgpaEl) {
            previewCgpaEl.textContent = totalCredits > 0
                ? `${cgpa.toFixed(2)} (${totalCredits.toFixed(1)} Credits Accumulated)`
                : (state.currentSemester === 1 ? "Freshman (Sem 1)" : "Enter SGPAs above to compute CGPA");
        }

        // 2. Header KPI Card "Current CGPA"
        if (elKpiCgpa) {
            elKpiCgpa.textContent = cgpa > 0 ? cgpa.toFixed(2) : "--";
        }

        // 3. Target CGPA Tracker "Current: X.XX"
        if (elTargetCurrentLabel) {
            elTargetCurrentLabel.textContent = `Current: ${cgpa > 0 ? cgpa.toFixed(2) : "0.00"}`;
        }

        // 4. Target CGPA Roadmap Calculations & Feasibility Badge
        if (elTargetInput) {
            updateRequiredSgpaCalculation(parseFloat(elTargetInput.value));
        }

        // 5. Impossible CGPA Modal fields
        if (elImpossibleCurrentCgpa) {
            elImpossibleCurrentCgpa.textContent = cgpa > 0 ? cgpa.toFixed(2) : "0.00";
        }
        if (elImpossibleTotalCredits) {
            elImpossibleTotalCredits.textContent = totalCredits.toFixed(1);
        }

        // 6. Academic Health KPI
        updateAcademicHealthScore(cgpa, totalCredits);

        // 7. Store in localStorage
        localStorage.setItem("gradewise_current_cgpa", cgpa.toFixed(2));
        try {
            const prof = JSON.parse(localStorage.getItem("gradewise_profile")) || {};
            prof.current_cgpa = cgpa;
            prof.total_credits = totalCredits;
            for (let s = 1; s < state.currentSemester; s++) {
                if (state.onboardingPrevSgpas[String(s)]) {
                    prof[`sem${s}_sgpa`] = state.onboardingPrevSgpas[String(s)];
                    localStorage.setItem(`sem${s}_sgpa`, String(state.onboardingPrevSgpas[String(s)]));
                }
            }
            localStorage.setItem("gradewise_profile", JSON.stringify(prof));
        } catch (e) {}

        // 8. Broadcast to other open tabs (sem1, sem2, sem3)
        if (syncChannel && opts.broadcast !== false) {
            syncChannel.postMessage({
                source: "copilot",
                sem: opts.sourceSem ? parseInt(opts.sourceSem) : null,
                sgpa: opts.sgpa || null,
                currentCgpa: cgpa,
                totalCredits: totalCredits
            });
        }

        // 9. Debounced sync to backend DB (/api/academic/onboard)
        if (opts.skipDbSync !== true) {
            clearTimeout(onboardDebounceTimer);
            onboardDebounceTimer = setTimeout(async () => {
                try {
                    await apiFetch("/academic/onboard", {
                        method: "POST",
                        body: JSON.stringify({
                            current_semester: state.currentSemester,
                            career_role: state.careerRole,
                            previous_sgpas: state.onboardingPrevSgpas
                        })
                    });
                } catch (e) {
                    console.warn("Auto-syncing CGPA change to backend:", e.message);
                }
            }, 600);
        }

        return cgpa;
    }

    async function loadAcademicProfile() {
        try {
            const res = await apiFetch("/academic/profile");
            if (res.success && res.data) {
                const data = res.data;
                state.profile = data;
                state.currentSemester = data.student.current_semester || 3;
                state.careerRole = data.student.career_role || "Full Stack Software Engineer";
                state.currentCgpa = data.current_cgpa || 0.0;
                state.targetCgpa = data.target_cgpa || 9.0;
                state.totalCredits = data.total_credits || data.total_credits_earned || 0.0;
                state.tokensLeft = data.student.tokens_left !== undefined ? data.student.tokens_left : 3;
                state.dailyLimit = data.student.daily_limit || 3;

                // Dynamically fetch previous semesters' data up to current semester
                fetchPreviousSemestersData(state.currentSemester);

                // Ensure current CGPA and credits are calculated from verified semester data
                updateCgpaEverywhere({ skipDbSync: true });

                // Render Journey Bar Badges
                if (elJourneySemBadge) {
                    elJourneySemBadge.innerHTML = `<i class="fas fa-graduation-cap"></i> Semester ${state.currentSemester}`;
                }
                if (elJourneyRoleBadge) {
                    elJourneyRoleBadge.innerHTML = `<i class="fas fa-briefcase"></i> ${escapeHtml(state.careerRole)}`;
                }

                // Render KPIs
                if (elKpiCgpa) {
                    elKpiCgpa.textContent = state.currentCgpa > 0 ? state.currentCgpa.toFixed(2) : "--";
                }
                if (elKpiTarget) {
                    elKpiTarget.textContent = state.targetCgpa.toFixed(2);
                }
                if (elKpiHealth) {
                    elKpiHealth.innerHTML = state.currentCgpa > 0 ? `${data.health_score || 85}<span style="font-size: 16px; color: var(--color-silver);">/100</span>` : `--<span style="font-size: 16px; color: var(--color-silver);">/100</span>`;
                }
                if (elKpiHealthStatus) {
                    if (state.currentCgpa === 0) {
                        elKpiHealthStatus.textContent = "Awaiting Grades";
                        elKpiHealthStatus.style.color = "var(--color-silver)";
                    } else if (data.health_score >= 85) {
                        elKpiHealthStatus.textContent = "Optimal Pace";
                        elKpiHealthStatus.style.color = "var(--color-duo-green)";
                    } else if (data.health_score >= 70) {
                        elKpiHealthStatus.textContent = "Good Progress";
                        elKpiHealthStatus.style.color = "var(--color-sky-blue)";
                    } else {
                        elKpiHealthStatus.textContent = "Attention Needed";
                        elKpiHealthStatus.style.color = "#dc2626";
                    }
                }
                if (elKpiHours) {
                    const hrs = data.logged_study_hours !== undefined ? data.logged_study_hours : 0;
                    elKpiHours.innerHTML = `${hrs.toFixed(1)}<span style="font-size: 16px; color: var(--color-silver);">h</span>`;
                }
                if (elKpiStreak) {
                    const streak = data.streak_days !== undefined ? data.streak_days : 0;
                    elKpiStreak.innerHTML = `${streak} <span style="font-size: 16px; color: var(--color-silver);">Days</span>`;
                }

                // Update Target Tracker Slider
                if (elTargetInput) {
                    elTargetInput.value = state.targetCgpa.toFixed(2);
                }
                if (elTargetDisplay) {
                    elTargetDisplay.textContent = state.targetCgpa.toFixed(2);
                }
                if (elTargetCurrentLabel) {
                    elTargetCurrentLabel.textContent = `Current: ${state.currentCgpa > 0 ? state.currentCgpa.toFixed(2) : "0.00"}`;
                }

                updateRequiredSgpaCalculation(state.targetCgpa);
                updateTokensDisplay();
                populateSubjectSelect(data.semesters);

                // Load Domain Certifications & Recommended Courses
                state.selectedCertDomain = state.careerRole;
                loadDomainCertifications(state.careerRole);

                // Update Timetable Showcase Card
                const elShowcaseTitle = document.getElementById("showcase-title");
                const elShowcaseRole = document.getElementById("showcase-role-name");
                if (elShowcaseTitle) {
                    elShowcaseTitle.textContent = `Semester ${state.currentSemester} Preparation Timetable`;
                }
                if (elShowcaseRole) {
                    elShowcaseRole.textContent = state.careerRole;
                }

                // Activate matching domain tab in switcher bar
                document.querySelectorAll(".domain-tab-btn").forEach(tab => {
                    if (tab.getAttribute("data-domain") === state.careerRole) {
                        tab.classList.add("active");
                    } else {
                        tab.classList.remove("active");
                    }
                });
            }
        } catch (err) {
            console.warn("Could not load academic profile:", err.message);
            if (elKpiCgpa) elKpiCgpa.textContent = "--";
            if (elKpiHealthStatus) elKpiHealthStatus.textContent = "Backend Offline";
        }
    }

    function populateSubjectSelect(semesters) {
        if (!selectTaskSubject || !semesters) return;
        const existingSubjects = new Map();

        semesters.forEach(s => {
            if (s.subjects) {
                s.subjects.forEach(sub => {
                    existingSubjects.set(sub.code, `${sub.code} — ${sub.name}`);
                });
            }
        });

        if (existingSubjects.size > 0) {
            selectTaskSubject.innerHTML = '<option value="">Select Enrolled Course...</option>';
            existingSubjects.forEach((label, code) => {
                const opt = document.createElement("option");
                opt.value = code;
                opt.textContent = label;
                selectTaskSubject.appendChild(opt);
            });
            const genOpt = document.createElement("option");
            genOpt.value = "CAREER";
            genOpt.textContent = "CAREER — Career Role Skill Building";
            selectTaskSubject.appendChild(genOpt);
        }
    }

    // ==========================================
    // 2. Target CGPA Forecast & Mathematical Feasibility (Popup on > 10.0)
    // ==========================================
    let hasShownImpossibleModal = false;

    function showImpossibleCgpaModal(target, reqSgpa, maxPossible) {
        if (!modalImpossibleCgpa) return;
        if (elImpossibleMsg) {
            elImpossibleMsg.innerHTML = `Your target of <strong>${target.toFixed(2)} CGPA</strong> requires an upcoming SGPA of <strong>${reqSgpa.toFixed(2)}</strong>. An SGPA or CGPA above 10.0 is not mathematically possible!`;
        }
        if (elImpossibleCurrentCgpa) {
            elImpossibleCurrentCgpa.textContent = state.currentCgpa > 0 ? state.currentCgpa.toFixed(2) : "0.00";
        }
        if (elImpossibleTotalCredits) {
            elImpossibleTotalCredits.textContent = state.totalCredits.toFixed(1);
        }
        if (elImpossibleMaxCgpa) {
            elImpossibleMaxCgpa.textContent = `${maxPossible.toFixed(2)} / 10.0`;
        }
        modalImpossibleCgpa.classList.add("open", "active");
    }

    function closeImpossibleCgpaModal() {
        if (modalImpossibleCgpa) modalImpossibleCgpa.classList.remove("open", "active");
    }

    if (btnImpossibleDismiss) {
        btnImpossibleDismiss.addEventListener("click", closeImpossibleCgpaModal);
    }

    if (btnImpossibleAdjustMax) {
        btnImpossibleAdjustMax.addEventListener("click", () => {
            const nextCredits = SEMESTER_CREDITS[state.currentSemester] || 25.0;
            const maxPossible = state.totalCredits > 0
                ? (((state.currentCgpa * state.totalCredits) + (10.0 * nextCredits)) / (state.totalCredits + nextCredits))
                : 10.0;
            const capped = Math.min(10.0, Math.floor(maxPossible * 20) / 20); // Snap to 0.05 step
            if (elTargetInput) {
                elTargetInput.value = capped.toFixed(2);
                if (elTargetDisplay) elTargetDisplay.textContent = capped.toFixed(2);
                updateRequiredSgpaCalculation(capped);
            }
            closeImpossibleCgpaModal();
            showToast("Target Adjusted", `Target reset to max achievable CGPA: ${capped.toFixed(2)}`, "info");
        });
    }

    if (modalImpossibleCgpa) {
        modalImpossibleCgpa.addEventListener("click", (e) => {
            if (e.target === modalImpossibleCgpa) closeImpossibleCgpaModal();
        });
    }

    function updateRequiredSgpaCalculation(target) {
        if (!elRequiredSgpaDisplay || !elFeasibilityBadge) return;

        const nextCredits = SEMESTER_CREDITS[state.currentSemester] || 25.0;
        let reqSgpa = 0.0;

        if (state.totalCredits === 0 || state.currentCgpa === 0) {
            reqSgpa = target;
        } else {
            const numerator = (target * (state.totalCredits + nextCredits)) - (state.currentCgpa * state.totalCredits);
            reqSgpa = numerator / nextCredits;
        }

        const maxPossibleCgpa = state.totalCredits > 0
            ? (((state.currentCgpa * state.totalCredits) + (10.0 * nextCredits)) / (state.totalCredits + nextCredits))
            : 10.0;

        if (reqSgpa > 10.0 || target > 10.0) {
            elRequiredSgpaDisplay.textContent = "> 10.00";
            elRequiredSgpaDisplay.style.color = "#dc2626";
            elFeasibilityBadge.textContent = `Infeasible: SGPA > 10.0 is impossible! (Max achievable: ${maxPossibleCgpa.toFixed(2)})`;
            elFeasibilityBadge.style.background = "#fee2e2";
            elFeasibilityBadge.style.color = "#dc2626";

            if (!hasShownImpossibleModal) {
                hasShownImpossibleModal = true;
                showImpossibleCgpaModal(target, reqSgpa, maxPossibleCgpa);
            }
        } else {
            hasShownImpossibleModal = false;
            elRequiredSgpaDisplay.style.color = "";
            elRequiredSgpaDisplay.textContent = Math.max(0.0, reqSgpa).toFixed(2);
            if (reqSgpa >= 9.2) {
                elFeasibilityBadge.textContent = "Challenging Stretch • Requires O/A+ in all courses";
                elFeasibilityBadge.style.background = "#ffedd5";
                elFeasibilityBadge.style.color = "#c2410c";
            } else if (reqSgpa >= 8.2) {
                elFeasibilityBadge.textContent = "Moderate Stretch (High Feasibility with regular study)";
                elFeasibilityBadge.style.background = "#fef3c7";
                elFeasibilityBadge.style.color = "#b45309";
            } else {
                elFeasibilityBadge.textContent = "Comfortable Target • Maintain current consistency";
                elFeasibilityBadge.style.background = "#dcfce7";
                elFeasibilityBadge.style.color = "#15803d";
            }
        }
    }

    let targetDebounceTimer = null;
    if (elTargetInput) {
        elTargetInput.addEventListener("input", (e) => {
            const val = parseFloat(e.target.value);
            if (elTargetDisplay) elTargetDisplay.textContent = val.toFixed(2);
            updateRequiredSgpaCalculation(val);

            clearTimeout(targetDebounceTimer);
            targetDebounceTimer = setTimeout(async () => {
                try {
                    await apiFetch("/academic/profile", {
                        method: "POST",
                        body: JSON.stringify({ target_cgpa: val })
                    });
                    state.targetCgpa = val;
                    if (elKpiTarget) elKpiTarget.textContent = val.toFixed(2);
                    showToast("Target Saved", `Desired CGPA target updated to ${val.toFixed(2)}`, "success");
                } catch (err) {
                    console.error("Failed to save target CGPA:", err);
                }
            }, 800);
        });
    }

    // ==========================================
    // 3. AI Onboarding & Career Timetable Wizard
    // ==========================================
    function openOnboardingModal() {
        if (!modalOnboarding) return;
        modalOnboarding.classList.add("open", "active");

        // Sync visual selections to state
        document.querySelectorAll(".sem-select-pill").forEach(pill => {
            const semNum = parseInt(pill.getAttribute("data-sem"));
            if (semNum === state.currentSemester) {
                pill.classList.add("selected");
            } else {
                pill.classList.remove("selected");
            }
        });

        document.querySelectorAll(".career-role-card").forEach(card => {
            const role = card.getAttribute("data-role");
            if (role === state.careerRole) {
                card.classList.add("selected");
            } else {
                card.classList.remove("selected");
            }
        });

        renderPreviousSemestersInputs(state.currentSemester);
    }

    function closeOnboardingModal() {
        if (!modalOnboarding) return;
        modalOnboarding.classList.remove("open", "active");
    }

    function renderPreviousSemestersInputs(currentSem) {
        if (!prevSemContainer) return;
        prevSemContainer.innerHTML = "";

        // Dynamically fetch any available records from DB and localStorage
        fetchPreviousSemestersData(currentSem);

        if (currentSem === 1) {
            prevSemContainer.innerHTML = `
                <div style="padding: 12px 14px; background: #eff6ff; border: 1.5px solid #bfdbfe; border-radius: 10px; font-size: 13px; color: #1e40af;">
                    <i class="fas fa-info-circle"></i> <strong>Freshman Semester:</strong> You are currently in your 1st Semester. No previous semester SGPAs required. You can track your marks directly in the <a href="sem1.html" style="font-weight: 800; color: #1d4ed8;">1st Semester Calculator</a>.
                </div>
            `;
            if (previewCgpaEl) previewCgpaEl.textContent = "Freshman (Sem 1)";
            return;
        }

        // Render previous semester input rows (1 to currentSem - 1)
        for (let s = 1; s < currentSem; s++) {
            const row = document.createElement("div");
            row.className = "prev-sem-row";
            const val = state.onboardingPrevSgpas[String(s)];
            const hasVal = val !== undefined && val !== null && !isNaN(val) && parseFloat(val) > 0;
            const displayVal = hasVal ? parseFloat(val).toFixed(2) : "";

            row.innerHTML = `
                <div>
                    <label style="display: flex; align-items: center; gap: 8px;">
                        <i class="fas fa-book-bookmark" style="color: var(--color-grape-soda);"></i>
                        <strong>Semester ${s} SGPA</strong>
                        ${hasVal ? `<span id="sem-${s}-badge" style="font-size: 11px; background: #dcfce7; color: #15803d; padding: 2px 7px; border-radius: 5px; font-weight: 700;"><i class="fas fa-check"></i> Recorded</span>` : `<span id="sem-${s}-badge" style="font-size: 11px; background: #fef3c7; color: #b45309; padding: 2px 7px; border-radius: 5px; font-weight: 700;"><i class="fas fa-clock"></i> Awaiting Entry</span>`}
                    </label>
                    <div style="margin-top: 4px;">
                        <a href="sem${s}.html" target="_blank" style="font-size: 11.5px; color: var(--color-sky-blue); font-weight: 700; text-decoration: none;">
                            <i class="fas fa-arrow-up-right-from-square"></i> Open Sem ${s} Calculator & Marksheet
                        </a>
                    </div>
                </div>
                <div class="sgpa-input-wrap">
                    <input type="number" class="onboard-sgpa-input" data-sem="${s}" value="${displayVal}" placeholder="0.00" min="0" max="10" step="0.01">
                    <span style="font-size: 11px; font-weight: 700; color: var(--color-silver);">/ 10</span>
                </div>
            `;

            prevSemContainer.appendChild(row);
        }

        // Add live input listener to calculate and reflect cumulative CGPA everywhere
        document.querySelectorAll(".onboard-sgpa-input").forEach(input => {
            const handleSgpaChange = (e) => {
                const s = e.target.getAttribute("data-sem");
                const v = parseFloat(e.target.value) || 0;
                state.onboardingPrevSgpas[s] = v;

                // Update row badge
                const badgeEl = document.getElementById(`sem-${s}-badge`);
                if (badgeEl) {
                    if (v > 0) {
                        badgeEl.innerHTML = '<i class="fas fa-check"></i> Recorded';
                        badgeEl.style.background = "#dcfce7";
                        badgeEl.style.color = "#15803d";
                    } else {
                        badgeEl.innerHTML = '<i class="fas fa-clock"></i> Awaiting Entry';
                        badgeEl.style.background = "#fef3c7";
                        badgeEl.style.color = "#b45309";
                    }
                }

                // Immediately reflect everywhere where current CGPA is mentioned
                updateCgpaEverywhere({ sourceSem: s, sgpa: v });
            };

            input.addEventListener("input", handleSgpaChange);
            input.addEventListener("change", handleSgpaChange);
        });

        updateCgpaEverywhere({ skipDbSync: true });
    }

    function calculatePreviewCgpa() {
        return updateCgpaEverywhere({ skipDbSync: true });
    }

    // Step 1: Semester Pill click listener
    document.querySelectorAll(".sem-select-pill").forEach(pill => {
        pill.addEventListener("click", () => {
            document.querySelectorAll(".sem-select-pill").forEach(p => p.classList.remove("selected"));
            pill.classList.add("selected");
            state.currentSemester = parseInt(pill.getAttribute("data-sem"));
            if (elJourneySemBadge) {
                elJourneySemBadge.innerHTML = `<i class="fas fa-graduation-cap"></i> Semester ${state.currentSemester}`;
            }
            renderPreviousSemestersInputs(state.currentSemester);
            updateCgpaEverywhere();
        });
    });

    // Step 2: Career Role card click listener
    document.querySelectorAll(".career-role-card").forEach(card => {
        card.addEventListener("click", () => {
            document.querySelectorAll(".career-role-card").forEach(c => c.classList.remove("selected"));
            card.classList.add("selected");
            state.careerRole = card.getAttribute("data-role");
        });
    });

    // Modal Trigger Buttons
    if (btnOpenOnboarding) {
        btnOpenOnboarding.addEventListener("click", openOnboardingModal);
    }
    if (btnCloseOnboarding) {
        btnCloseOnboarding.addEventListener("click", closeOnboardingModal);
    }
    if (modalOnboarding) {
        modalOnboarding.addEventListener("click", (e) => {
            if (e.target === modalOnboarding) closeOnboardingModal();
        });
    }

    // Standard course catalog for LPU engineering curricula
    const SEMESTER_COURSE_CATALOG = {
        1: [
            { code: "MTH165", name: "Mathematics for Engineers", credits: 4.0, lever: "Primary Mathematical Logic & Calculus Foundation" },
            { code: "INT108", name: "Python Programming", credits: 4.0, lever: "Scripting, Data Structures & Algorithm Prototyping" },
            { code: "ECE249", name: "Basic Electrical & Electronics", credits: 3.0, lever: "Circuit Theory & Hardware Fundamentals" },
            { code: "CHE110", name: "Environmental Studies", credits: 2.0, lever: "Interdisciplinary Sustainability Principles" },
            { code: "CSE111", name: "Orientation to Computing-I", credits: 2.0, lever: "Linux CLI, Git & Software Tooling" },
            { code: "CSE326", name: "Internet Programming Lab", credits: 2.0, lever: "Web UI, DOM & Modern Frontend Practice" }
        ],
        2: [
            { code: "MTH166", name: "Differential Equations & Vector Calc", credits: 4.0, lever: "Advanced Engineering Mathematics & Physics Modeling" },
            { code: "CSE101", name: "Computer Programming (C++)", credits: 4.0, lever: "Core Problem Solving & Memory Management" },
            { code: "INT306", name: "Database Management Systems", credits: 4.0, lever: "Relational Modeling, SQL & Transaction ACIDity" },
            { code: "MEC136", name: "Engineering Drawing (AutoCAD)", credits: 4.0, lever: "Spatial Visualization & CAD Principles" },
            { code: "PHY110", name: "Engineering Physics", credits: 3.0, lever: "Semiconductor Physics, Optics & Waves" },
            { code: "CSE320", name: "Software Engineering", credits: 3.0, lever: "SDLC, Design Patterns & Agile Methodologies" }
        ],
        3: [
            { code: "CSE205", name: "Data Structures & Algorithms", credits: 4.0, lever: "Primary Placement Filter & Technical Coding Foundation" },
            { code: "CSE202", name: "Object Oriented Programming (C++)", credits: 4.0, lever: "Software Architecture, OOP Paradigms & Polymorphism" },
            { code: "MTH401", name: "Discrete Mathematics", credits: 4.0, lever: "Combinatorics, Graph Theory & Computability Foundations" },
            { code: "CSE306", name: "Computer Networks", credits: 3.0, lever: "OSI Stack, TCP/IP, Sockets & Distributed Systems" },
            { code: "CSE276", name: "AI Foundations (or CSE423 Cloud)", credits: 3.0, lever: "Specialization Track Core Competencies" },
            { code: "PEL134", name: "Communication Skills-II", credits: 3.0, lever: "Corporate Presentation & Technical Reporting" }
        ],
        4: [
            { code: "CSE310", name: "Programming in Java", credits: 4.0, lever: "Enterprise Java, JVM Internals & Multithreading" },
            { code: "CSE211", name: "Computer Organization & Design", credits: 4.0, lever: "Instruction Set Architecture & CPU Microarchitecture" },
            { code: "MTH302", name: "Probability & Statistics", credits: 4.0, lever: "Stochastic Processes & Statistical Machine Learning" },
            { code: "CSE316", name: "Operating Systems", credits: 3.0, lever: "Kernel Scheduling, Virtual Memory & Concurrency" },
            { code: "INT255", name: "Mathematics Behind ML", credits: 3.0, lever: "Matrix Factorization & Gradient Optimization" }
        ]
    };

    // Save & Generate Career-Weighted Timetable
    if (btnWizardSaveGenerate) {
        btnWizardSaveGenerate.addEventListener("click", async () => {
            const originalText = btnWizardSaveGenerate.innerHTML;
            btnWizardSaveGenerate.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating Timetable...';
            btnWizardSaveGenerate.disabled = true;

            // Ensure we read active selections from modal DOM
            const selectedSemPill = document.querySelector(".sem-select-pill.selected");
            if (selectedSemPill) {
                const sVal = parseInt(selectedSemPill.getAttribute("data-sem"));
                if (!isNaN(sVal) && sVal >= 1 && sVal <= 4) state.currentSemester = sVal;
            }
            const selectedRoleCard = document.querySelector(".career-role-card.selected");
            if (selectedRoleCard) {
                const rVal = selectedRoleCard.getAttribute("data-role");
                if (rVal) state.careerRole = rVal;
            }
            document.querySelectorAll(".onboard-sgpa-input").forEach(inp => {
                const s = inp.getAttribute("data-sem");
                const v = parseFloat(inp.value);
                if (!isNaN(v) && v > 0) {
                    state.onboardingPrevSgpas[s] = v;
                    localStorage.setItem(`sem${s}_sgpa`, String(v));
                }
            });

            // Update CGPA immediately across the page
            updateCgpaEverywhere();

            try {
                const res = await apiFetch("/academic/onboard", {
                    method: "POST",
                    body: JSON.stringify({
                        current_semester: state.currentSemester,
                        career_role: state.careerRole,
                        previous_sgpas: state.onboardingPrevSgpas
                    })
                });

                closeOnboardingModal();
                showToast("Timetable Built!", `Configured for Semester ${state.currentSemester} targeting ${state.careerRole}. Redirecting to timetable...`, "success");

                await loadAcademicProfile();
                await loadDomainCertifications(state.careerRole);

                setTimeout(() => {
                    window.location.href = "timetable.html";
                }, 800);
            } catch (err) {
                showToast("Configuration Failed", err.message, "warning");
            } finally {
                btnWizardSaveGenerate.innerHTML = originalText;
                btnWizardSaveGenerate.disabled = false;
            }
        });
    }

    // ==========================================
    // 4. Academic Report PDF Generation (jsPDF)
    // ==========================================
    function generateAcademicReportPdf() {
        if (!window.jspdf) {
            alert("PDF Generation Library is loading. Please try again in a moment.");
            return;
        }

        const { jsPDF } = window.jspdf;
        const doc = new jsPDF("p", "mm", "a4");

        const studentName = state.profile && state.profile.student ? state.profile.student.name : "Sagnik Chakraborty";
        const program = state.profile && state.profile.student ? state.profile.student.program : "B.Tech (CSE - AI and ML)";
        const currentSem = state.currentSemester;
        const careerRole = state.careerRole;
        const cgpa = state.currentCgpa > 0 ? state.currentCgpa.toFixed(2) : calculatePreviewCgpa().toFixed(2);
        const targetCgpa = state.targetCgpa.toFixed(2);

        // Header Background
        doc.setFillColor(107, 33, 168); // Purple brand
        doc.rect(0, 0, 210, 38, "F");

        // Header Text
        doc.setTextColor(255, 255, 255);
        doc.setFontSize(20);
        doc.setFont("helvetica", "bold");
        doc.text("GradeWise AI • Cumulative Academic Audit & Report", 14, 18);

        doc.setFontSize(10);
        doc.setFont("helvetica", "normal");
        doc.text("Official Academic Progression & Role Competency Report | Lovely Professional University", 14, 26);
        doc.text(`Generated on: ${new Date().toLocaleDateString()} ${new Date().toLocaleTimeString()}`, 14, 32);

        let y = 50;

        // Section 1: Student & Career Profile Card
        doc.setFillColor(248, 250, 252);
        doc.roundedRect(14, y, 182, 34, 3, 3, "F");
        doc.setDrawColor(226, 232, 240);
        doc.roundedRect(14, y, 182, 34, 3, 3, "S");

        doc.setTextColor(30, 41, 59);
        doc.setFontSize(11);
        doc.setFont("helvetica", "bold");
        doc.text(`Student Name: ${studentName}`, 20, y + 8);
        doc.text(`Program: ${program}`, 20, y + 16);
        doc.text(`Current Enrolled Semester: Semester ${currentSem}`, 20, y + 24);

        doc.setTextColor(107, 33, 168);
        doc.text(`Target Career Role: ${careerRole}`, 105, y + 8);
        doc.setTextColor(22, 101, 52);
        doc.text(`Cumulative CGPA: ${cgpa} / 10.0`, 105, y + 16);
        doc.setTextColor(180, 83, 9);
        doc.text(`Goal Target CGPA: ${targetCgpa} / 10.0`, 105, y + 24);

        y += 44;

        // Section 2: Historical Semester Performance Table
        doc.setTextColor(15, 23, 42);
        doc.setFontSize(13);
        doc.setFont("helvetica", "bold");
        doc.text("1. Historical Semester Performance & Credit Accumulation", 14, y);
        y += 6;

        doc.setFillColor(241, 245, 249);
        doc.rect(14, y, 182, 8, "F");
        doc.setFontSize(9);
        doc.setFont("helvetica", "bold");
        doc.text("Semester", 20, y + 5.5);
        doc.text("Total Credits", 60, y + 5.5);
        doc.text("Recorded SGPA", 110, y + 5.5);
        doc.text("Academic Status", 155, y + 5.5);
        y += 8;

        doc.setFont("helvetica", "normal");
        let totalHistoricCredits = 0;
        let totalHistoricPoints = 0;

        for (let s = 1; s < currentSem; s++) {
            const sgpaRaw = state.onboardingPrevSgpas[String(s)];
            const hasSgpa = sgpaRaw !== undefined && sgpaRaw !== null && !isNaN(sgpaRaw) && parseFloat(sgpaRaw) > 0;
            const cr = SEMESTER_CREDITS[s] || 24.0;
            const sgpaVal = hasSgpa ? parseFloat(sgpaRaw) : 0.0;
            if (hasSgpa) {
                totalHistoricCredits += cr;
                totalHistoricPoints += (sgpaVal * cr);
            }
            const status = !hasSgpa ? "Pending Entry" : sgpaVal >= 8.0 ? "Excellent" : sgpaVal >= 7.0 ? "Very Good" : "Passed";

            doc.setFillColor(s % 2 === 0 ? 255 : 248, s % 2 === 0 ? 255 : 250, s % 2 === 0 ? 255 : 252);
            doc.rect(14, y, 182, 7, "F");
            doc.text(`Semester ${s}`, 20, y + 5);
            doc.text(`${cr.toFixed(1)} Credits`, 60, y + 5);
            doc.text(hasSgpa ? sgpaVal.toFixed(2) : "Awaiting Entry", 110, y + 5);
            doc.text(status, 155, y + 5);
            y += 7;
        }

        // Cumulative Summary Row
        const calcCgpa = totalHistoricCredits > 0 ? (totalHistoricPoints / totalHistoricCredits).toFixed(2) : cgpa;
        doc.setFillColor(243, 232, 255);
        doc.rect(14, y, 182, 8, "F");
        doc.setFont("helvetica", "bold");
        doc.setTextColor(107, 33, 168);
        doc.text("Cumulative Standing", 20, y + 5.5);
        doc.text(`${totalHistoricCredits.toFixed(1)} Total Credits`, 60, y + 5.5);
        doc.text(`${calcCgpa} CGPA`, 110, y + 5.5);
        doc.text("Active", 155, y + 5.5);
        y += 16;

        // Section 3: Current Semester High-Credit Strategy
        doc.setTextColor(15, 23, 42);
        doc.setFontSize(13);
        doc.setFont("helvetica", "bold");
        doc.text(`2. Semester ${currentSem} High-Credit Levers & Strategy`, 14, y);
        y += 6;

        doc.setFontSize(9.5);
        doc.setFont("helvetica", "normal");
        doc.setTextColor(71, 85, 105);
        doc.text("In university GPA weighting, 4-credit courses contribute more than double the weight of 2-credit subjects.", 14, y);
        y += 5;
        doc.text("Scoring an A+ or O grade in 4-credit courses is your highest-return lever to propel your CGPA towards your goal.", 14, y);
        y += 8;

        const currentCourses = SEMESTER_COURSE_CATALOG[currentSem] || SEMESTER_COURSE_CATALOG[3];

        currentCourses.slice(0, 5).forEach(c => {
            doc.setFillColor(248, 250, 252);
            doc.roundedRect(14, y, 182, 10, 2, 2, "F");
            doc.setFont("helvetica", "bold");
            doc.setTextColor(15, 23, 42);
            doc.text(`${c.code} (${c.credits} Credits): ${c.name}`, 18, y + 4.5);
            doc.setFont("helvetica", "normal");
            doc.setTextColor(100, 116, 139);
            doc.text(`Strategic Impact: ${c.lever}`, 18, y + 8.5);
            y += 12;
        });

        y += 4;

        // Section 4: Target Career Role Timetable Plan
        doc.setTextColor(15, 23, 42);
        doc.setFontSize(13);
        doc.setFont("helvetica", "bold");
        doc.text(`3. Personalised Timetable Alignment for: ${careerRole}`, 14, y);
        y += 6;

        doc.setFontSize(9.5);
        doc.setFont("helvetica", "normal");
        doc.setTextColor(71, 85, 105);
        doc.text("Your weekly timetable has been generated with deep study slots for high-credit courses and dedicated weekend career prep:", 14, y);
        y += 6;

        doc.setTextColor(30, 41, 59);
        doc.text("• Weekdays (Mon - Fri): 09:00 AM - 05:00 PM University Classes. Study Sessions: 05:30 PM - 09:00 PM.", 18, y);
        y += 5;
        doc.text("• Saturday (10:00 AM - 12:00 PM): Dedicated Hands-on Project & Code Lab for target career competencies.", 18, y);
        y += 5;
        doc.text("• Sunday (04:00 PM - 06:00 PM): Portfolio Building, Algorithm Practice & Revision Buffer Window.", 18, y);
        y += 12;

        // Footer & Signature
        doc.setDrawColor(203, 213, 225);
        doc.line(14, 280, 196, 280);
        doc.setFontSize(8.5);
        doc.setTextColor(148, 163, 184);
        doc.text("Generated by GradeWise AI • Academic Copilot & Smart Study Planner • Made by Sagnik Chakraborty", 14, 285);
        doc.text("Page 1 of 1 • Verified Academic Audit", 155, 285);

        // Download
        doc.save(`GradeWise_Academic_Report_Sem${currentSem}.pdf`);
        showToast("Report Downloaded", `Academic Report for Semester ${currentSem} saved as PDF.`, "success");
    }

    if (btnDownloadAcademicReport) {
        btnDownloadAcademicReport.addEventListener("click", generateAcademicReportPdf);
    }
    if (btnWizardDownloadPdf) {
        btnWizardDownloadPdf.addEventListener("click", generateAcademicReportPdf);
    }

    // ==========================================
    // 5. Smart Study Planner & Adaptive Engine
    // ==========================================
    async function loadPlanner() {
        try {
            const res = await apiFetch("/planner");
            if (res.success && res.data) {
                state.calendarDays = res.data.calendar || [];
                state.tasks = res.data.tasks || [];
                state.missedTasks = state.tasks.filter(t => t.status === "missed");

                renderAdaptiveBanner();
                renderWeeklyCalendar();
                renderTaskList();
            }
        } catch (err) {
            console.warn("Could not load study planner:", err.message);
            renderTaskListEmptyState("Failed to connect to study planner backend.");
        }
    }

    function renderAdaptiveBanner() {
        if (!elAdaptiveBanner) return;

        if (state.missedTasks.length > 0) {
            const missed = state.missedTasks[0];
            elAdaptiveBanner.style.display = "flex";
            if (elAdaptiveCount) {
                elAdaptiveCount.textContent = `${state.missedTasks.length} Incomplete Session${state.missedTasks.length > 1 ? "s" : ""} Detected`;
            }
            if (elAdaptiveTitle) {
                elAdaptiveTitle.textContent = `Session Missed: ${missed.title}`;
            }
            if (elAdaptiveDesc) {
                elAdaptiveDesc.textContent = `You missed the scheduled session for ${missed.subject_code}. Our adaptive planner can automatically reallocate this to your Saturday buffer window without overloading weekdays.`;
            }
        } else {
            elAdaptiveBanner.style.display = "none";
        }
    }

    function renderWeeklyCalendar() {
        if (!elWeeklyStrip) return;
        elWeeklyStrip.innerHTML = "";

        const defaultDays = [
            { id: "mon", name: "Mon", date: 1 },
            { id: "tue", name: "Tue", date: 2 },
            { id: "wed", name: "Wed", date: 3 },
            { id: "thu", name: "Thu", date: 4 },
            { id: "fri", name: "Fri", date: 5 },
            { id: "sat", name: "Sat (Buffer)", date: 6 },
            { id: "sun", name: "Sun (Buffer)", date: 7 }
        ];

        const daysToRender = state.calendarDays.length > 0 ? state.calendarDays : defaultDays;

        daysToRender.forEach(d => {
            const cell = document.createElement("div");
            const isSelected = state.activeDayFilter.toLowerCase() === d.name.toLowerCase().split(" ")[0];
            cell.className = `calendar-day-cell ${isSelected ? "active-day" : ""}`;

            const taskCount = d.count !== undefined ? d.count : (d.task_count || 0);
            const taskHours = d.hours !== undefined ? d.hours : (d.total_hours || 0);

            cell.innerHTML = `
                <span class="day-name">${d.name}</span>
                <span class="day-number">${d.date}</span>
                <span class="day-tasks-badge">${taskCount} tasks</span>
                <span class="day-hours">${taskHours.toFixed(1)}h</span>
            `;

            cell.addEventListener("click", () => {
                const dayKey = d.name.split(" ")[0];
                if (state.activeDayFilter === dayKey) {
                    state.activeDayFilter = "all";
                } else {
                    state.activeDayFilter = dayKey;
                }
                renderWeeklyCalendar();
                renderTaskList();
            });

            elWeeklyStrip.appendChild(cell);
        });
    }

    function renderTaskList() {
        if (!elTasksContainer) return;
        elTasksContainer.innerHTML = "";

        let filtered = [...state.tasks];

        // Filter by day
        if (state.activeDayFilter !== "all") {
            filtered = filtered.filter(t => t.day_name && t.day_name.toLowerCase().startsWith(state.activeDayFilter.toLowerCase()));
        }

        // Filter by status pill
        if (state.activeStatusFilter === "pending") {
            filtered = filtered.filter(t => t.status === "pending" || t.status === "missed");
        } else if (state.activeStatusFilter === "completed") {
            filtered = filtered.filter(t => t.status === "completed");
        } else if (state.activeStatusFilter === "high") {
            filtered = filtered.filter(t => t.priority === "high");
        }

        if (filtered.length === 0) {
            renderTaskListEmptyState();
            return;
        }

        filtered.forEach(task => {
            const card = document.createElement("div");
            const isDone = task.status === "completed";
            card.className = `task-item-card ${isDone ? "completed" : ""}`;

            const priorityClass = task.priority === "high" ? "high" : task.priority === "low" ? "low" : "medium";
            const priorityLabel = task.priority ? task.priority.toUpperCase() : "STANDARD";
            const isCareer = task.subject_code === "CAREER";

            card.innerHTML = `
                <input
                    type="checkbox"
                    class="task-check-input"
                    data-task-id="${task.id}"
                    ${isDone ? "checked" : ""}
                >
                <div class="task-details">
                    <div class="task-tags-row">
                        <span class="task-priority-pill ${priorityClass}">${priorityLabel}</span>
                        ${isCareer ? '<span style="font-size: 11px; font-weight: 800; background: #f3e8ff; color: var(--color-grape-soda); padding: 2px 8px; border-radius: 6px;"><i class="fas fa-briefcase"></i> CAREER ROLE</span>' : `<span style="font-size: 11px; font-weight: 800; color: var(--color-silver);">${task.subject_code}</span>`}
                        <span style="font-size: 11px; font-weight: 700; color: #64748b;"><i class="far fa-calendar"></i> ${task.day_name || "Daily"}</span>
                    </div>
                    <div class="task-title">${escapeHtml(task.title)}</div>
                    <div class="task-meta">
                        <span><i class="fas fa-clock"></i> ${task.time_window || `${task.duration_hours || 1.5}h`}</span>
                        ${task.status === "missed" ? '<span style="color: #dc2626; font-weight: 800;"><i class="fas fa-triangle-exclamation"></i> Incomplete</span>' : ""}
                        ${task.status === "rescheduled" ? '<span style="color: #16a34a; font-weight: 800;"><i class="fas fa-arrows-rotate"></i> Auto-Rebalanced</span>' : ""}
                    </div>
                </div>
                <div class="task-actions">
                    <button class="task-icon-btn danger delete-task-btn" data-task-id="${task.id}" title="Delete session">
                        <i class="fas fa-trash-can"></i>
                    </button>
                </div>
            `;

            const checkbox = card.querySelector(".task-check-input");
            checkbox.addEventListener("change", async (e) => {
                const checked = e.target.checked;
                await toggleTaskCompletion(task.id, checked);
            });

            const delBtn = card.querySelector(".delete-task-btn");
            if (delBtn) {
                delBtn.addEventListener("click", async (e) => {
                    e.stopPropagation();
                    await deleteTask(task.id);
                });
            }

            elTasksContainer.appendChild(card);
        });
    }

    async function deleteTask(taskId) {
        try {
            await apiFetch(`/planner/tasks/${taskId}`, { method: "DELETE" });
            state.tasks = state.tasks.filter(t => t.id !== taskId);
            state.missedTasks = state.tasks.filter(t => t.status === "missed");
            renderAdaptiveBanner();
            renderWeeklyCalendar();
            renderTaskList();
            showToast("Session Removed", "Study session deleted successfully.", "info");
        } catch (err) {
            showToast("Delete Failed", err.message, "warning");
        }
    }

    function renderTaskListEmptyState(customMsg) {
        if (!elTasksContainer) return;
        elTasksContainer.innerHTML = `
            <div style="text-align: center; padding: 36px 16px; color: var(--color-silver); width: 100%;">
                <i class="fas fa-calendar-check" style="font-size: 38px; color: var(--color-duo-green); margin-bottom: 12px; display: block;"></i>
                <h4 style="color: var(--color-almost-black); margin-bottom: 6px;">No Study Sessions Found</h4>
                <p style="font-size: 13px; max-width: 440px; margin: 0 auto 16px auto;">${customMsg || "You don't have any sessions matching the selected filter. Click '+ Add Session' or generate a fresh schedule with AI."}</p>
                <button id="generate-initial-plan-btn" class="btn btn-primary" style="padding: 10px 20px; font-size: 13px;">
                    <i class="fas fa-wand-magic-sparkles"></i> Generate AI Study Schedule
                </button>
            </div>
        `;
        const genBtn = document.getElementById("generate-initial-plan-btn");
        if (genBtn) {
            genBtn.addEventListener("click", () => openOnboardingModal());
        }
    }

    async function toggleTaskCompletion(taskId, isCompleted) {
        try {
            await apiFetch(`/planner/tasks/${taskId}`, {
                method: "PATCH",
                body: JSON.stringify({ completed: isCompleted })
            });
            showToast("Task Updated", isCompleted ? "Great work! Session marked completed." : "Task marked pending.", "success");
            await loadPlanner();
            await loadAcademicProfile();
        } catch (err) {
            showToast("Update Failed", err.message, "warning");
        }
    }

    // Filter toolbar pills
    document.querySelectorAll(".planner-filter-pills .filter-pill").forEach(pill => {
        pill.addEventListener("click", () => {
            document.querySelectorAll(".planner-filter-pills .filter-pill").forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            state.activeStatusFilter = pill.getAttribute("data-filter") || "all";
            renderTaskList();
        });
    });

    // Add Session Modal
    if (btnAddTask && modalAddTask) {
        btnAddTask.addEventListener("click", () => {
            modalAddTask.classList.add("open", "active");
        });

        const closeBtns = modalAddTask.querySelectorAll(".modal-close-btn, .modal-cancel-btn");
        closeBtns.forEach(btn => btn.addEventListener("click", () => {
            modalAddTask.classList.remove("open", "active");
        }));

        modalAddTask.addEventListener("click", (e) => {
            if (e.target === modalAddTask) modalAddTask.classList.remove("open", "active");
        });
    }

    if (formAddTask) {
        formAddTask.addEventListener("submit", async (e) => {
            e.preventDefault();
            const title = document.getElementById("new-task-title").value.trim();
            const subject = document.getElementById("new-task-subject").value;
            const day = document.getElementById("new-task-day").value;
            const priority = document.getElementById("new-task-priority").value;
            const time = document.getElementById("new-task-time").value;

            if (!title) return;

            try {
                await apiFetch("/planner/tasks", {
                    method: "POST",
                    body: JSON.stringify({
                        title: `${subject}: ${title}`,
                        subject_code: subject,
                        day: day,
                        priority: priority,
                        time: time,
                        duration_hours: 1.5
                    })
                });
                formAddTask.reset();
                modalAddTask.classList.remove("open", "active");
                showToast("Session Added", `Scheduled "${title}" on ${day}.`, "success");
                await loadPlanner();
            } catch (err) {
                showToast("Could Not Add Task", err.message, "warning");
            }
        });
    }

    // Adaptive Rebalancing
    if (btnRebalance) {
        btnRebalance.addEventListener("click", async () => {
            if (elRebalanceOverlay) {
                elRebalanceOverlay.classList.add("active");
                if (elSimStepText) elSimStepText.textContent = "Analyzing Missed Tasks & Weekday Workload...";
                if (elSimSubtext) elSimSubtext.textContent = "Checking course credit weights, component deadlines, and buffer capacity";
            }

            try {
                const res = await apiFetch("/planner/reschedule", { method: "POST" });

                setTimeout(() => {
                    if (elSimStepText) elSimStepText.textContent = "Rebalancing into Saturday Buffer Window...";
                    if (elSimSubtext) elSimSubtext.textContent = "Adjusting study durations to preserve exam readiness";
                }, 800);

                setTimeout(async () => {
                    if (elRebalanceOverlay) elRebalanceOverlay.classList.remove("active");
                    showToast("Schedule Rebalanced", res.message || "Missed tasks redistributed without overloading weekdays.", "success");
                    await loadPlanner();
                }, 1600);
            } catch (err) {
                if (elRebalanceOverlay) elRebalanceOverlay.classList.remove("active");
                showToast("Rebalance Error", err.message, "warning");
            }
        });
    }

    // ==========================================
    // 7. Domain Industry Certifications & Timetable Adjustment
    // ==========================================
    async function loadDomainCertifications(domain) {
        const targetDomain = domain || state.selectedCertDomain || state.careerRole || "Full Stack Software Engineer";
        state.selectedCertDomain = targetDomain;

        if (elActiveDomainName) {
            elActiveDomainName.textContent = targetDomain;
        }

        // Update active tab in domain switcher
        if (elDomainSwitcherBar) {
            elDomainSwitcherBar.querySelectorAll(".domain-tab-btn").forEach(btn => {
                if (btn.getAttribute("data-domain") === targetDomain) {
                    btn.classList.add("active");
                } else {
                    btn.classList.remove("active");
                }
            });
        }

        try {
            const res = await apiFetch(`/planner/certifications?domain=${encodeURIComponent(targetDomain)}`);
            if (res.success && Array.isArray(res.certifications)) {
                state.certifications = res.certifications;
                if (elCertsCountBadge) {
                    elCertsCountBadge.innerHTML = `<i class="fas fa-star" style="color: #f59e0b;"></i> ${res.count} Curated`;
                }
                renderCertifications();
            }
        } catch (err) {
            console.warn("Failed to load domain certifications:", err.message);
            if (elCertsGrid) {
                elCertsGrid.innerHTML = `
                    <div style="grid-column: 1/-1; text-align: center; padding: 30px; color: var(--color-silver);">
                        <i class="fas fa-triangle-exclamation" style="font-size: 32px; color: #ef4444; margin-bottom: 8px;"></i>
                        <p style="font-size: 13px;">Failed to load certifications for ${escapeHtml(targetDomain)}.</p>
                    </div>
                `;
            }
        }
    }

    function renderCertifications() {
        if (!elCertsGrid) return;
        elCertsGrid.innerHTML = "";

        let filtered = [...state.certifications];
        if (state.activeCertLevel && state.activeCertLevel !== "all") {
            filtered = filtered.filter(c => c.level.toLowerCase().includes(state.activeCertLevel.toLowerCase()));
        }

        if (filtered.length === 0) {
            elCertsGrid.innerHTML = `
                <div style="grid-column: 1/-1; text-align: center; padding: 36px 16px; color: var(--color-silver);">
                    <i class="fas fa-filter" style="font-size: 32px; color: var(--color-silver); margin-bottom: 8px;"></i>
                    <p style="font-size: 13px; font-weight: 700;">No certifications matching the "${escapeHtml(state.activeCertLevel)}" filter.</p>
                </div>
            `;
            return;
        }

        // Check which certifications are already scheduled in current tasks
        const scheduledCertCodes = new Set(
            state.tasks
                .filter(t => t.subject_code === "CAREER" && t.title)
                .map(t => {
                    const match = t.title.match(/\(([^)]+)\)/);
                    return match ? match[1].trim() : "";
                })
                .filter(Boolean)
        );

        filtered.forEach(cert => {
            const card = document.createElement("div");
            card.className = "cert-card";
            const levelClass = cert.level ? cert.level.toLowerCase().split("/")[0].trim() : "intermediate";
            const isAlreadyScheduled = scheduledCertCodes.has(cert.code);

            const skillsHtml = (cert.skills || []).slice(0, 5).map(s => `<span class="skill-tag">${escapeHtml(s)}</span>`).join("");

            card.innerHTML = `
                <div>
                    <div class="cert-card-header">
                        <div class="cert-issuer-badge">
                            <i class="${cert.issuer_icon || 'fas fa-certificate'}"></i>
                            <span>${escapeHtml(cert.issuer)}</span>
                        </div>
                        <span class="cert-level-badge ${levelClass}">${escapeHtml(cert.level)}</span>
                    </div>

                    <div class="cert-code-tag">${escapeHtml(cert.code)}</div>
                    <h4 class="cert-title">${escapeHtml(cert.title)}</h4>
                    <p class="cert-desc">${escapeHtml(cert.description)}</p>

                    <div class="cert-meta-row">
                        <span title="Estimated Duration"><i class="fas fa-clock"></i> ${escapeHtml(cert.duration)}</span>
                        <span title="Student Rating"><i class="fas fa-star" style="color: #f59e0b;"></i> ${cert.rating || '4.8'}</span>
                        <span title="Enrolled Learners"><i class="fas fa-users"></i> ${escapeHtml(cert.learners || '100k+')}</span>
                    </div>

                    <div class="cert-skills-tags">
                        ${skillsHtml}
                    </div>
                </div>

                <div class="cert-actions-row">
                    <button class="add-cert-to-planner-btn ${isAlreadyScheduled ? 'added' : ''}" data-cert-id="${cert.id}">
                        <i class="fas ${isAlreadyScheduled ? 'fa-check' : 'fa-calendar-plus'}"></i>
                        <span>${isAlreadyScheduled ? 'In Timetable' : 'Add to Timetable'}</span>
                    </button>
                    <a href="${cert.url}" target="_blank" rel="noopener noreferrer" class="cert-link-btn" title="View Syllabus & Official Certification Guide">
                        <i class="fas fa-arrow-up-right-from-square"></i>
                    </a>
                </div>
            `;

            const addBtn = card.querySelector(".add-cert-to-planner-btn");
            if (addBtn) {
                addBtn.addEventListener("click", async (e) => {
                    e.preventDefault();
                    await scheduleCertificationInPlanner(cert, addBtn);
                });
            }

            elCertsGrid.appendChild(card);
        });
    }

    async function scheduleCertificationInPlanner(cert, btnElement) {
        if (!cert) return;
        const origHtml = btnElement.innerHTML;
        btnElement.disabled = true;
        btnElement.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Scheduling...`;

        try {
            const res = await apiFetch("/planner/certifications/schedule", {
                method: "POST",
                body: JSON.stringify({
                    cert_id: cert.id,
                    day: cert.default_day || "Sat",
                    time: cert.default_time_window || "10:00 AM - 12:00 PM (2.0h)"
                })
            });

            if (res.success) {
                btnElement.classList.add("added");
                btnElement.innerHTML = `<i class="fas fa-check"></i> In Timetable`;
                showToast("Added to Study Timetable!", `"${cert.title}" prep scheduled on ${cert.default_day || "Sat"}.`, "success");

                // Refresh planner to show updated weekly timetable
                await loadPlanner();

                // Smooth scroll to the scheduled sessions panel
                const plannerEl = document.querySelector(".planner-sessions-panel");
                if (plannerEl) {
                    plannerEl.scrollIntoView({ behavior: "smooth", block: "start" });
                }
            } else {
                throw new Error(res.message || "Failed to schedule certification");
            }
        } catch (err) {
            btnElement.disabled = false;
            btnElement.innerHTML = origHtml;
            showToast("Scheduling Failed", err.message, "warning");
        }
    }

    // Domain Switcher & Filter Event Listeners
    if (elDomainSwitcherBar) {
        elDomainSwitcherBar.querySelectorAll(".domain-tab-btn").forEach(btn => {
            btn.addEventListener("click", () => {
                const domain = btn.getAttribute("data-domain");
                if (domain) {
                    loadDomainCertifications(domain);
                }
            });
        });
    }

    if (elCertLevelFilters) {
        elCertLevelFilters.querySelectorAll(".cert-filter-pill").forEach(pill => {
            pill.addEventListener("click", () => {
                elCertLevelFilters.querySelectorAll(".cert-filter-pill").forEach(p => p.classList.remove("active"));
                pill.classList.add("active");
                state.activeCertLevel = pill.getAttribute("data-level") || "all";
                renderCertifications();
            });
        });
    }

    // ==========================================
    // 8. Gemini-Powered Chatbot with Token Limit (3/Day)
    // ==========================================
    function updateTokensDisplay() {
        if (elChatTokensCount) {
            elChatTokensCount.textContent = state.tokensLeft;
        }
        if (elChatTriggerTokensCount) {
            elChatTriggerTokensCount.textContent = state.tokensLeft;
        }

        const triggerBadge = document.getElementById("chat-trigger-tokens-badge");
        if (triggerBadge) {
            if (state.tokensLeft <= 0) {
                triggerBadge.innerHTML = `<i class="fas fa-lock" style="color: #ef4444;"></i> 0/${state.dailyLimit}`;
            } else {
                triggerBadge.innerHTML = `<i class="fas fa-coins" style="color: #f59e0b;"></i> <span id="chat-trigger-tokens-count">${state.tokensLeft}</span>/${state.dailyLimit}`;
            }
        }

        if (elChatTokensPill) {
            if (state.tokensLeft <= 0) {
                elChatTokensPill.classList.add("exhausted");
                elChatTokensPill.innerHTML = `<i class="fas fa-lock"></i> 0/${state.dailyLimit} Left`;
            } else {
                elChatTokensPill.classList.remove("exhausted");
                elChatTokensPill.innerHTML = `<i class="fas fa-coins" style="color: #f59e0b;"></i> <span id="chat-tokens-count">${state.tokensLeft}</span>/${state.dailyLimit} Left`;
            }
        }

        if (elChatTokensExhaustedBanner) {
            elChatTokensExhaustedBanner.style.display = state.tokensLeft <= 0 ? "block" : "none";
        }

        if (elChatInput && btnChatSend) {
            if (state.tokensLeft <= 0) {
                elChatInput.disabled = true;
                elChatInput.placeholder = "Daily limit reached (3/3 queries). Resets tomorrow at midnight.";
                btnChatSend.disabled = true;
            } else {
                elChatInput.disabled = false;
                elChatInput.placeholder = `Ask Copilot about exams, grades, or study plans (${state.tokensLeft} left today)...`;
                btnChatSend.disabled = false;
            }
        }
    }

    async function loadTokens() {
        try {
            const res = await apiFetch("/copilot/tokens");
            if (res.success) {
                state.tokensLeft = res.tokens_left;
                state.dailyLimit = res.daily_limit;
                updateTokensDisplay();
            }
        } catch (err) {
            console.warn("Could not load tokens status:", err);
        }
    }

    async function loadChatHistory() {
        if (!elChatMessages) return;

        try {
            const res = await apiFetch("/copilot/history");
            if (res.success && res.messages && res.messages.length > 0) {
                elChatMessages.innerHTML = "";
                res.messages.forEach(msg => {
                    appendChatBubble(msg.role === "user" ? "user" : "bot", msg.content, msg.created_at);
                });
                scrollChatToBottom();
            }
        } catch (err) {
            console.warn("Could not load chat history:", err.message);
        }
    }

    function appendChatBubble(role, content, timeStr) {
        if (!elChatMessages) return;
        const wrapper = document.createElement("div");
        wrapper.className = `chat-bubble-wrapper ${role}`;

        const timestamp = timeStr || "Just now";
        const senderLabel = role === "user" ? "You" : "Copilot AI";

        wrapper.innerHTML = `
            <div class="chat-bubble">
                ${role === "bot" ? parseMarkdown(content) : `<p>${escapeHtml(content)}</p>`}
            </div>
            <div class="chat-timestamp">${timestamp} • ${senderLabel}</div>
        `;

        elChatMessages.appendChild(wrapper);
        scrollChatToBottom();
        return wrapper;
    }

    function showTypingBubble() {
        if (!elChatMessages) return null;
        const wrapper = document.createElement("div");
        wrapper.className = "chat-bubble-wrapper bot typing-bubble";
        wrapper.id = "typing-indicator-bubble";
        wrapper.innerHTML = `
            <div class="chat-bubble" style="display: flex; gap: 6px; align-items: center; padding: 12px 18px;">
                <span class="typing-dot" style="width: 8px; height: 8px; background: var(--color-grape-soda); border-radius: 50%; animation: bounce 1.2s infinite ease-in-out;"></span>
                <span class="typing-dot" style="width: 8px; height: 8px; background: var(--color-grape-soda); border-radius: 50%; animation: bounce 1.2s infinite ease-in-out; animation-delay: 0.2s;"></span>
                <span class="typing-dot" style="width: 8px; height: 8px; background: var(--color-grape-soda); border-radius: 50%; animation: bounce 1.2s infinite ease-in-out; animation-delay: 0.4s;"></span>
            </div>
            <div class="chat-timestamp">Thinking • Copilot AI</div>
        `;
        elChatMessages.appendChild(wrapper);
        scrollChatToBottom();
        return wrapper;
    }

    function removeTypingBubble() {
        const bubble = document.getElementById("typing-indicator-bubble");
        if (bubble) bubble.remove();
    }

    function scrollChatToBottom() {
        if (elChatMessages) {
            elChatMessages.scrollTop = elChatMessages.scrollHeight;
        }
    }

    async function sendChatMessage(messageText) {
        if (state.tokensLeft <= 0) {
            showToast("Daily Limit Reached", "You have used your 3 free questions for today. Tokens reset tomorrow!", "warning");
            return;
        }

        const text = (messageText || (elChatInput ? elChatInput.value : "")).trim();
        if (!text || state.isChatSending) return;

        state.isChatSending = true;
        if (elChatInput) elChatInput.value = "";
        if (btnChatSend) btnChatSend.disabled = true;

        // Append user bubble
        appendChatBubble("user", text);
        const typingEl = showTypingBubble();

        try {
            const res = await apiFetch("/copilot/chat", {
                method: "POST",
                body: JSON.stringify({ message: text })
            });

            removeTypingBubble();

            const botReply = (res && (res.reply || res.response)) || (res && res.data && (res.data.reply || res.data.response));
            if (res.success && botReply) {
                appendChatBubble("bot", botReply);
                const tokensRemaining = (res.tokens_left !== undefined)
                    ? res.tokens_left
                    : ((res.data && res.data.tokens_left !== undefined) ? res.data.tokens_left : state.tokensLeft - 1);
                state.tokensLeft = tokensRemaining;
                updateTokensDisplay();
                showToast("Token Used", `${state.tokensLeft} question(s) left today`, "info");
            } else {
                throw new Error(res.error || res.message || "Failed to generate AI response.");
            }
        } catch (err) {
            removeTypingBubble();
            console.error("Chat error:", err);
            appendChatBubble("bot", `⚠️ **AI Copilot Notice**: ${err.message}`);
            if (err.message.includes("Limit Reached") || err.message.includes("429")) {
                state.tokensLeft = 0;
                updateTokensDisplay();
            }
        } finally {
            state.isChatSending = false;
            updateTokensDisplay();
            if (elChatInput && state.tokensLeft > 0) elChatInput.focus();
        }
    }

    if (btnChatSend) {
        btnChatSend.addEventListener("click", () => sendChatMessage());
    }

    if (elChatInput) {
        elChatInput.addEventListener("keydown", (e) => {
            if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendChatMessage();
            }
        });
    }

    if (btnChatReset) {
        btnChatReset.addEventListener("click", async () => {
            if (typeof window !== "undefined" && typeof window.confirm === "function") {
                if (!window.confirm("Are you sure you want to clear your conversation history with Copilot?")) return;
            }
            try {
                const res = await apiFetch("/copilot/chat/reset", {
                    method: "POST",
                    body: JSON.stringify({ reset_tokens: true })
                });
                state.tokensLeft = (res && res.tokens_left !== undefined) ? res.tokens_left : 3;
                updateTokensDisplay();
                if (elChatMessages) {
                    elChatMessages.innerHTML = `
                        <div class="chat-bubble-wrapper bot">
                            <div class="chat-bubble">
                                <p><strong>Conversation cleared.</strong> 👋 I'm ready for new questions about your coursework, SGPA forecasts, or study plans.</p>
                            </div>
                            <div class="chat-timestamp">Just now • Copilot AI</div>
                        </div>
                    `;
                }
                showToast("Chat Cleared", "Conversation history reset successfully.", "info");
            } catch (err) {
                showToast("Clear Failed", err.message, "warning");
            }
        });
    }

    // Quick suggestion chips
    document.querySelectorAll(".chat-suggestions-shelf .suggestion-chip").forEach(chip => {
        chip.addEventListener("click", () => {
            const prompt = chip.textContent.trim();
            sendChatMessage(prompt);
        });
    });

    // ==========================================
    // Floating Chatbot Controls & Listeners
    // ==========================================
    function openChatbot() {
        if (popupChatWindow) {
            popupChatWindow.classList.remove("minimized");
        }
        if (btnChatTrigger) {
            btnChatTrigger.classList.add("hidden");
        }
        scrollChatToBottom();
        if (elChatInput && !elChatInput.disabled) {
            setTimeout(() => elChatInput.focus(), 120);
        }
    }

    function closeChatbot() {
        if (popupChatWindow) {
            popupChatWindow.classList.add("minimized");
        }
        if (btnChatTrigger) {
            btnChatTrigger.classList.remove("hidden");
        }
    }

    function toggleChatbot() {
        if (!popupChatWindow) return;
        if (popupChatWindow.classList.contains("minimized")) {
            openChatbot();
        } else {
            closeChatbot();
        }
    }

    if (btnChatTrigger) {
        btnChatTrigger.addEventListener("click", openChatbot);
    }

    if (btnChatClose) {
        btnChatClose.addEventListener("click", closeChatbot);
    }

    if (navCopilotPill) {
        navCopilotPill.addEventListener("click", (e) => {
            if (window.location.pathname.endsWith("copilot.html") || window.location.pathname.endsWith("copilot")) {
                e.preventDefault();
                openChatbot();
            }
        });
    }

    document.addEventListener("keydown", (e) => {
        if (e.key === "Escape" && popupChatWindow && !popupChatWindow.classList.contains("minimized")) {
            closeChatbot();
        }
    });

    // ==========================================
    // Cross-Page Academic Synchronization
    // Listens for mark updates from sem1, sem2, sem3
    // ==========================================
    if (syncChannel) {
        syncChannel.onmessage = (event) => {
            const data = event.data;
            if (data && data.source !== "copilot" && data.sem) {
                state.onboardingPrevSgpas[String(data.sem)] = data.sgpa;

                // If modal is currently open, update input and badge
                const input = document.querySelector(`.onboard-sgpa-input[data-sem="${data.sem}"]`);
                if (input) {
                    input.value = data.sgpa.toFixed(2);
                }
                const badgeEl = document.getElementById(`sem-${data.sem}-badge`);
                if (badgeEl) {
                    badgeEl.innerHTML = '<i class="fas fa-check"></i> Recorded';
                    badgeEl.style.background = "#dcfce7";
                    badgeEl.style.color = "#15803d";
                }

                // Immediately recalculate and reflect everywhere
                updateCgpaEverywhere({ broadcast: false });
            }
        };
    }

    window.addEventListener("storage", (e) => {
        if (e.key === "sem1_sgpa" || e.key === "sem2_sgpa" || e.key === "gradewise_profile" || e.key === "cgpa_data_sem1" || e.key === "cgpa_data") {
            fetchPreviousSemestersData(state.currentSemester);
            updateCgpaEverywhere({ broadcast: false });
        }
    });

    // ==========================================
    // INITIALIZATION
    // ==========================================
    async function init() {
        try {
            await Promise.allSettled([
                loadAcademicProfile(),
                loadTokens(),
                loadPlanner(),
                loadChatHistory()
            ]);

            // If user hasn't configured their journey, open the setup wizard
            if (!localStorage.getItem("gradewise_journey_setup_done")) {
                setTimeout(() => {
                    openOnboardingModal();
                    localStorage.setItem("gradewise_journey_setup_done", "true");
                }, 600);
            }
        } catch (err) {
            console.error("Initialization error:", err);
        }
    }

    init();
});
