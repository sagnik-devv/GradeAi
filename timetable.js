/**
 * GradeWise AI — Dedicated Smart Study Timetable & Curriculum Curation
 * Features:
 * - Active Semester Coursework Curation (based on completed prior semesters)
 * - Complete Backlog Recovery Integration with visual BACKLOG badges
 * - Persistent Selected Certifications scheduling and progress tracking
 * - Strict Weekday 3.0h Max Study Time Allocation (outside 9-5 college classes: 17:30–21:00)
 * - Weekend 6.0h Deep Work Allocation (Academics, Backlogs + Domain Certifications)
 * - Intelligent Curation Engine with Gemini advisory & deterministic scheduler fallback
 * - Real-time Checkbox Completion, Deletion, and Custom Session Scheduling
 * - Rule-Based Adaptive Rescheduling Engine
 * - Floating Gemini Chatbot Widget with 3 Questions/Day Limit
 */

document.addEventListener("DOMContentLoaded", () => {
    // Current Year footer
    const curYear = document.getElementById("current-year");
    if (curYear) curYear.textContent = new Date().getFullYear();

    const API_BASE = window.location.protocol.startsWith("http") ? `${window.location.origin}/api` : "http://127.0.0.1:5001/api";

    // Application State
    const state = {
        profile: null,
        upcomingSemester: 3,
        careerRole: "Full Stack Software Engineer",
        calendarDays: [],
        tasks: [],
        currentCourses: [],
        backlogs: [],
        selectedCertifications: [],
        summary: {},
        activeDayFilter: "all",
        activeStatusFilter: "all",
        missedTasks: [],
        tokensLeft: 3,
        dailyLimit: 3,
        isChatSending: false
    };

    // DOM Elements - Hero & Summary Strip
    const elKpiSemester = document.getElementById("kpi-target-semester");
    const elKpiCourses = document.getElementById("kpi-current-courses");
    const elKpiBacklogsCount = document.getElementById("kpi-backlogs-count");
    const elKpiBacklogsStatus = document.getElementById("kpi-backlogs-status");
    const elKpiSelectedCerts = document.getElementById("kpi-selected-certs");
    const elKpiCertsStatus = document.getElementById("kpi-certs-status");
    const elKpiWeeklyHours = document.getElementById("kpi-weekly-hours");
    const elKpiComplianceStatus = document.getElementById("kpi-compliance-status");

    // Journey Badges & Actions
    const elTtSemBadge = document.getElementById("tt-sem-badge");
    const elTtRoleBadge = document.getElementById("tt-role-badge");
    const btnRegenerate = document.getElementById("regenerate-timetable-btn") || document.getElementById("recurate-timetable-btn");

    // Curation Breakdown Panels
    const elPanelCoursesCount = document.getElementById("panel-courses-count");
    const elCurrentCoursesList = document.getElementById("current-courses-list");
    const elPanelBacklogsBadge = document.getElementById("panel-backlogs-badge");
    const elBacklogsList = document.getElementById("backlogs-list");
    const elPanelCertsBadge = document.getElementById("panel-certs-badge");
    const elSelectedCertsList = document.getElementById("selected-certs-list");

    // Adaptive Engine Alert Banner
    const elAdaptiveBanner = document.getElementById("adaptive-engine-banner");
    const elAdaptiveCount = document.getElementById("adaptive-alert-count");
    const btnRebalance = document.getElementById("rebalance-schedule-btn");
    const elRebalanceOverlay = document.getElementById("rebalance-sim-overlay");
    const elSimStepText = document.getElementById("sim-step-text");
    const elSimSubtext = document.getElementById("sim-subtext");

    // Planner Strip & Container
    const elWeeklyStrip = document.getElementById("weekly-calendar-strip");
    const elTasksContainer = document.getElementById("tasks-container");
    const btnAddTask = document.getElementById("add-task-btn");
    const modalAddTask = document.getElementById("add-task-modal");
    const formAddTask = document.getElementById("add-task-form");
    const selectTaskSubject = document.getElementById("new-task-subject");
    const elToastContainer = document.getElementById("toast-container");

    // Chatbot Floating Widget
    const popupChatWindow = document.getElementById("chatbot-popup-window");
    const btnChatTrigger = document.getElementById("chatbot-floating-trigger");
    const btnChatClose = document.getElementById("chat-close-btn");
    const elChatTriggerTokensCount = document.getElementById("chat-trigger-tokens-count");
    const elChatMessages = document.getElementById("chat-messages-body");
    const elChatInput = document.getElementById("chat-user-input");
    const btnChatSend = document.getElementById("chat-send-btn");
    const btnChatReset = document.getElementById("chat-reset-btn");
    const elChatTokensCount = document.getElementById("chat-tokens-count");
    const elChatTokensPill = document.getElementById("chat-tokens-pill");
    const elChatTokensExhaustedBanner = document.getElementById("chat-tokens-exhausted-banner");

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
                <div style="font-weight: 800; font-size: 13px;">${escapeHtml(title)}</div>
                <div style="font-size: 12px; color: var(--color-silver);">${escapeHtml(message)}</div>
            </div>
            <button style="background: none; border: none; cursor: pointer; color: var(--color-silver);" onclick="this.parentElement.remove()">&times;</button>
        `;
        elToastContainer.appendChild(toast);
        setTimeout(() => toast.remove(), 4500);
    }

    function escapeHtml(str) {
        if (str === null || str === undefined) return "";
        return String(str)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");
    }

    function parseMarkdown(text) {
        if (!text) return "";
        let html = escapeHtml(text);
        html = html.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
        html = html.replace(/\*(.*?)\*/g, "<em>$1</em>");
        html = html.replace(/`([^`]+)`/g, "<code>$1</code>");
        const lines = html.split("\n");
        let processedLines = [];
        let inList = false;
        for (let line of lines) {
            let trimmed = line.trim();
            if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
                if (!inList) {
                    processedLines.push("<ul style='margin: 6px 0 6px 18px; padding-left: 0;'>");
                    inList = true;
                }
                processedLines.push(`<li>${trimmed.substring(2)}</li>`);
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
    // 1. Load Academic Profile
    // ==========================================
    async function loadAcademicProfile() {
        try {
            const res = await apiFetch("/academic/profile");
            if (res.success && res.data) {
                const data = res.data;
                state.profile = data;
                state.careerRole = data.student.career_role || "Full Stack Software Engineer";

                if (data.student && data.student.current_semester) {
                    state.upcomingSemester = data.student.current_semester;
                } else {
                    const completedSems = (data.semesters || []).filter(s => s.sgpa > 0).map(s => s.semester_number);
                    state.upcomingSemester = completedSems.length > 0 ? Math.min(4, Math.max(...completedSems) + 1) : 3;
                }

                state.tokensLeft = data.student.tokens_left !== undefined ? data.student.tokens_left : 3;
                state.dailyLimit = data.student.daily_limit || 3;

                // Update Badges
                if (elTtSemBadge) {
                    elTtSemBadge.innerHTML = `<i class="fas fa-graduation-cap"></i> Active: Semester ${state.upcomingSemester}`;
                }
                if (elTtRoleBadge) {
                    elTtRoleBadge.innerHTML = `<i class="fas fa-briefcase"></i> ${escapeHtml(state.careerRole)}`;
                }

                updateTokensDisplay();
                populateSubjectSelect();
            }
        } catch (err) {
            console.warn("Could not load academic profile:", err.message);
        }
    }

    function populateSubjectSelect() {
        if (!selectTaskSubject) return;
        selectTaskSubject.innerHTML = '<option value="">Select Course or Domain...</option>';

        // Populate with current courses from state if available
        if (state.currentCourses && state.currentCourses.length > 0) {
            state.currentCourses.forEach(c => {
                const opt = document.createElement("option");
                opt.value = c.code;
                opt.textContent = `${c.code}: ${c.name} (${c.credits} cr)`;
                selectTaskSubject.appendChild(opt);
            });
        }

        // Add backlogs if any
        if (state.backlogs && state.backlogs.length > 0) {
            state.backlogs.forEach(b => {
                const opt = document.createElement("option");
                opt.value = b.code;
                opt.textContent = `[BACKLOG] ${b.code}: ${b.name}`;
                selectTaskSubject.appendChild(opt);
            });
        }

        // Add Career & Certification option
        const optCareer = document.createElement("option");
        optCareer.value = "CAREER";
        optCareer.textContent = `CAREER: ${state.careerRole} (Certification Prep)`;
        selectTaskSubject.appendChild(optCareer);
    }

    // ==========================================
    // 2. Study Planner & Weekly Timetable Engine
    // ==========================================
    async function loadPlanner() {
        try {
            const res = await apiFetch("/planner");
            if (res.success && res.data) {
                const p = res.data;
                state.calendarDays = p.calendar || [];
                state.tasks = p.tasks || [];
                state.currentCourses = p.current_courses || [];
                state.backlogs = p.backlogs || [];
                state.selectedCertifications = p.selected_certifications || [];
                state.summary = p.summary || {};
                state.missedTasks = state.tasks.filter(t => t.status === "missed");

                renderSummaryStrip();
                renderCurrentCourses();
                renderBacklogs();
                renderSelectedCertifications();
                renderAdaptiveBanner();
                renderWeeklyCalendar();
                renderTaskList();
                populateSubjectSelect();
            }
        } catch (err) {
            console.warn("Could not load study planner:", err.message);
            renderTaskListEmptyState("Failed to connect to study planner backend.");
        }
    }

    function renderSummaryStrip() {
        const s = state.summary || {};
        const sem = s.current_semester || state.upcomingSemester;

        if (elKpiSemester) elKpiSemester.textContent = `Semester ${sem}`;
        if (elKpiCourses) elKpiCourses.textContent = `${s.total_current_courses || state.currentCourses.length} Active Courses`;
        
        const backlogsCount = s.total_backlogs !== undefined ? s.total_backlogs : state.backlogs.length;
        if (elKpiBacklogsCount) {
            elKpiBacklogsCount.textContent = `${backlogsCount} Backlog${backlogsCount === 1 ? '' : 's'}`;
        }
        if (elKpiBacklogsStatus) {
            elKpiBacklogsStatus.textContent = backlogsCount > 0 ? "Requires Clearance" : "Clean Record";
            elKpiBacklogsStatus.style.color = backlogsCount > 0 ? "#b91c1c" : "#16a34a";
        }

        const certsCount = s.total_selected_certifications !== undefined ? s.total_selected_certifications : state.selectedCertifications.length;
        if (elKpiSelectedCerts) {
            elKpiSelectedCerts.textContent = `${certsCount} Selected`;
        }
        if (elKpiCertsStatus) {
            elKpiCertsStatus.textContent = certsCount > 0 ? "Curated & Linked" : "Explore Catalog";
        }

        const totalHours = s.total_weekly_hours !== undefined ? s.total_weekly_hours : 0.0;
        if (elKpiWeeklyHours) {
            elKpiWeeklyHours.innerHTML = `${totalHours}<span style="font-size: 15px; color: var(--color-silver);">h / wk</span>`;
        }

        const compliant = (s.weekday_compliance !== false) && (s.weekend_compliance !== false);
        if (elKpiComplianceStatus) {
            elKpiComplianceStatus.textContent = compliant ? "Caps Enforced (100%)" : "Constraint Check";
            elKpiComplianceStatus.style.color = compliant ? "#16a34a" : "#d97706";
        }
    }

    function renderCurrentCourses() {
        if (!elCurrentCoursesList) return;
        elCurrentCoursesList.innerHTML = "";

        if (elPanelCoursesCount) {
            elPanelCoursesCount.textContent = `${state.currentCourses.length} Courses`;
        }

        if (state.currentCourses.length === 0) {
            elCurrentCoursesList.innerHTML = `
                <div class="curation-empty-box">
                    <i class="fas fa-book-open"></i>
                    <strong>No Enrolled Courses Found</strong>
                    <p>Click "Regenerate Timetable" to curate Semester ${state.upcomingSemester} courses.</p>
                </div>
            `;
            return;
        }

        state.currentCourses.forEach(c => {
            const card = document.createElement("div");
            card.className = "curated-course-card";
            card.innerHTML = `
                <div class="curated-card-info">
                    <div class="curated-card-code">
                        <span>${escapeHtml(c.code)}</span>
                        <span>•</span>
                        <span>${c.credits} Credits</span>
                    </div>
                    <div class="curated-card-title">${escapeHtml(c.name)}</div>
                    <div class="curated-card-meta">
                        <span><i class="fas fa-calendar-check" style="color: var(--color-duo-green);"></i> ${c.scheduled_sessions || 0} scheduled</span>
                        <span><i class="fas fa-clock"></i> ${c.total_hours || 0}h / wk</span>
                    </div>
                </div>
            `;
            elCurrentCoursesList.appendChild(card);
        });
    }

    function renderBacklogs() {
        if (!elBacklogsList) return;
        elBacklogsList.innerHTML = "";

        const count = state.backlogs.length;
        if (elPanelBacklogsBadge) {
            elPanelBacklogsBadge.textContent = `${count} BACKLOG${count === 1 ? '' : 'S'}`;
            elPanelBacklogsBadge.style.background = count > 0 ? "#dc2626" : "#16a34a";
        }

        if (count === 0) {
            elBacklogsList.innerHTML = `
                <div class="curation-empty-box">
                    <i class="fas fa-circle-check" style="color: #16a34a;"></i>
                    <strong style="color: #16a34a;">No Active Backlogs!</strong>
                    <p>All previously enrolled courses have been cleared. Clean academic record.</p>
                </div>
            `;
            return;
        }

        state.backlogs.forEach(b => {
            const card = document.createElement("div");
            card.className = "curated-backlog-card";
            const priorityLabel = (b.priority || "high").toUpperCase();

            card.innerHTML = `
                <div class="curated-card-info">
                    <div class="curated-card-code" style="color: #b91c1c;">
                        <span class="backlog-tag-badge">BACKLOG</span>
                        <span>Sem ${b.original_semester}</span>
                        <span>•</span>
                        <span>${b.credits} Credits</span>
                        <span>•</span>
                        <span style="font-weight: 800; color: #dc2626;">Attempt: ${b.attempts || 1}</span>
                    </div>
                    <div class="curated-card-title" style="color: #991b1b; font-weight: 800;">${escapeHtml(b.code)}: ${escapeHtml(b.name)}</div>
                    <div class="curated-card-meta">
                        <span style="color: #dc2626; font-weight: 700;"><i class="fas fa-fire"></i> Priority: ${priorityLabel}</span>
                        <span><i class="fas fa-clock"></i> ${b.scheduled_sessions || 0} sessions (${b.total_hours || 0}h)</span>
                    </div>
                </div>
            `;
            elBacklogsList.appendChild(card);
        });
    }

    function renderSelectedCertifications() {
        if (!elSelectedCertsList) return;
        elSelectedCertsList.innerHTML = "";

        const count = state.selectedCertifications.length;
        if (elPanelCertsBadge) {
            elPanelCertsBadge.textContent = `${count} Selected`;
        }

        if (count === 0) {
            elSelectedCertsList.innerHTML = `
                <div class="curation-empty-box">
                    <i class="fas fa-certificate" style="color: #9333ea;"></i>
                    <strong>No Selected Certifications</strong>
                    <p>Select target industry certifications to schedule weekend deep work sessions.</p>
                    <a href="copilot.html" class="btn btn-outline" style="margin-top: 8px; font-size: 11px; padding: 4px 10px; display: inline-flex; align-items: center; gap: 4px;">
                        <i class="fas fa-plus"></i> Browse Certifications
                    </a>
                </div>
            `;
            return;
        }

        state.selectedCertifications.forEach(sc => {
            const card = document.createElement("div");
            card.className = "curated-cert-card";
            const pct = Math.round(sc.progress_pct || 0);

            card.innerHTML = `
                <div style="display: flex; justify-content: space-between; align-items: flex-start; gap: 8px;">
                    <div>
                        <div style="font-size: 11px; font-weight: 800; color: #7e22ce;">${escapeHtml(sc.provider)} • ${escapeHtml(sc.domain)}</div>
                        <div style="font-size: 13px; font-weight: 700; color: #1e1b4b; margin-top: 2px;">${escapeHtml(sc.title)}</div>
                    </div>
                    <button class="remove-cert-btn" data-cert-id="${sc.cert_id}" title="Remove from study plan" style="background: none; border: none; cursor: pointer; color: #94a3b8; font-size: 13px;">
                        <i class="fas fa-times"></i>
                    </button>
                </div>
                <div class="cert-progress-track">
                    <div class="cert-progress-fill" style="width: ${pct}%;"></div>
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; font-size: 11px; color: #64748b; margin-top: 2px;">
                    <span>${pct}% completed</span>
                    <span><i class="fas fa-calendar-check" style="color: #9333ea;"></i> ${sc.scheduled_sessions || 0} sess (${sc.total_hours || 0}h)</span>
                </div>
            `;

            const removeBtn = card.querySelector(".remove-cert-btn");
            if (removeBtn) {
                removeBtn.addEventListener("click", async (e) => {
                    e.stopPropagation();
                    if (confirm(`Remove "${sc.title}" from your selected certifications?`)) {
                        await removeCertification(sc.cert_id);
                    }
                });
            }

            elSelectedCertsList.appendChild(card);
        });
    }

    async function removeCertification(certId) {
        try {
            await apiFetch(`/planner/certifications/${certId}`, { method: "DELETE" });
            showToast("Certification Removed", "Removed from your active study plan.", "info");
            await loadPlanner();
        } catch (err) {
            showToast("Remove Failed", err.message, "warning");
        }
    }

    function renderAdaptiveBanner() {
        if (!elAdaptiveBanner) return;
        if (state.missedTasks.length > 0) {
            elAdaptiveBanner.style.display = "flex";
            if (elAdaptiveCount) {
                elAdaptiveCount.textContent = `${state.missedTasks.length} Incomplete Session(s) Detected`;
            }
        } else {
            elAdaptiveBanner.style.display = "none";
        }
    }

    function renderWeeklyCalendar() {
        if (!elWeeklyStrip) return;
        elWeeklyStrip.innerHTML = "";

        state.calendarDays.forEach(day => {
            const cell = document.createElement("div");
            const dayKey = day.name;
            const isSelected = state.activeDayFilter === dayKey;

            cell.className = `calendar-day-cell ${day.is_today ? "active-day" : ""} ${isSelected ? "selected-filter-day" : ""}`;

            const isWeekend = dayKey === "Sat" || dayKey === "Sun";
            const targetCap = isWeekend ? 6.0 : 3.0;
            const hoursNum = parseFloat(day.hours || 0);
            const isCompliant = (hoursNum <= targetCap + 0.01);

            const complianceHtml = isCompliant
                ? `<span class="day-compliance-pill compliant"><i class="fas fa-check"></i> ${hoursNum.toFixed(1)}h / ${targetCap.toFixed(1)}h</span>`
                : `<span class="day-compliance-pill violation"><i class="fas fa-triangle-exclamation"></i> ${hoursNum.toFixed(1)}h (Over)</span>`;

            const sessLabel = day.count === 1 ? "1 session" : `${day.count} sessions`;

            cell.innerHTML = `
                <span class="day-name">${escapeHtml(day.name)}</span>
                <span class="day-date">${day.date}</span>
                <span class="day-tasks-badge">${sessLabel}</span>
                ${complianceHtml}
            `;

            cell.addEventListener("click", () => {
                state.activeDayFilter = (state.activeDayFilter === dayKey) ? "all" : dayKey;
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

        // Day filter
        if (state.activeDayFilter && state.activeDayFilter !== "all") {
            filtered = filtered.filter(t => t.day_name === state.activeDayFilter);
        }

        // Status / Category filter
        if (state.activeStatusFilter === "pending") {
            filtered = filtered.filter(t => t.status === "pending" || t.status === "rescheduled");
        } else if (state.activeStatusFilter === "completed") {
            filtered = filtered.filter(t => t.status === "completed");
        } else if (state.activeStatusFilter === "high") {
            filtered = filtered.filter(t => t.priority === "high" || t.priority === "critical");
        } else if (state.activeStatusFilter === "backlog") {
            filtered = filtered.filter(t => t.is_backlog || t.task_type === "backlog");
        } else if (state.activeStatusFilter === "academic") {
            filtered = filtered.filter(t => !t.is_backlog && !t.is_certification && t.subject_code !== "CAREER");
        } else if (state.activeStatusFilter === "career") {
            filtered = filtered.filter(t => t.is_certification || t.subject_code === "CAREER");
        }

        if (filtered.length === 0) {
            renderTaskListEmptyState();
            return;
        }

        filtered.forEach(task => {
            const card = document.createElement("div");
            const isDone = task.status === "completed";
            card.className = `task-item-card ${isDone ? "completed" : ""}`;

            const priorityClass = task.priority === "critical" ? "high" : (task.priority === "high" ? "high" : (task.priority === "low" ? "low" : "medium"));
            const priorityLabel = (task.priority || "STANDARD").toUpperCase();

            // Tag badges
            let tagBadgeHtml = "";
            if (task.is_backlog) {
                tagBadgeHtml = `<span class="backlog-tag-badge"><i class="fas fa-triangle-exclamation"></i> BACKLOG</span>`;
            } else if (task.is_certification || task.subject_code === "CAREER") {
                tagBadgeHtml = `<span class="task-priority-pill" style="background: #f3e8ff; color: #7e22ce; font-weight: 800;"><i class="fas fa-award"></i> CERTIFICATION</span>`;
            } else {
                tagBadgeHtml = `<span class="subject-code-tag">${escapeHtml(task.subject_code)}</span>`;
            }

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
                        ${tagBadgeHtml}
                        <span style="font-size: 11px; font-weight: 700; color: #64748b;"><i class="far fa-calendar"></i> ${escapeHtml(task.day_name || "Daily")}</span>
                    </div>
                    <div class="task-title">${escapeHtml(task.title)}</div>
                    <div class="task-meta">
                        <span><i class="fas fa-clock"></i> ${escapeHtml(task.time_window || `${task.duration_hours || 1.5}h`)}</span>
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

    function renderTaskListEmptyState(customMsg) {
        if (!elTasksContainer) return;
        elTasksContainer.innerHTML = `
            <div style="text-align: center; padding: 40px 16px; color: var(--color-silver); width: 100%;">
                <i class="fas fa-calendar-check" style="font-size: 40px; color: var(--color-duo-green); margin-bottom: 12px; display: block;"></i>
                <h4 style="color: var(--color-almost-black); margin-bottom: 6px;">No Study Sessions Found</h4>
                <p style="font-size: 13px;">${customMsg || "No study tasks match the active filter criteria."}</p>
                <button id="empty-add-btn" class="btn btn-outline" style="margin-top: 14px; font-size: 12px; padding: 8px 16px;">
                    <i class="fas fa-plus"></i> Schedule Study Session
                </button>
            </div>
        `;
        const emptyAddBtn = document.getElementById("empty-add-btn");
        if (emptyAddBtn && modalAddTask) {
            emptyAddBtn.addEventListener("click", () => modalAddTask.classList.add("open", "active"));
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
        } catch (err) {
            showToast("Update Failed", err.message, "warning");
        }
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

    // Filter Pills Event Listeners
    document.querySelectorAll(".planner-filter-pills .filter-pill").forEach(pill => {
        pill.addEventListener("click", () => {
            document.querySelectorAll(".planner-filter-pills .filter-pill").forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            state.activeStatusFilter = pill.getAttribute("data-filter") || "all";
            renderTaskList();
        });
    });

    // Regenerate Timetable Button
    if (btnRegenerate) {
        btnRegenerate.addEventListener("click", async () => {
            const orig = btnRegenerate.innerHTML;
            btnRegenerate.disabled = true;
            btnRegenerate.innerHTML = `<i class="fas fa-spinner fa-spin"></i> Curating...`;

            try {
                const res = await apiFetch("/planner/generate", {
                    method: "POST",
                    body: JSON.stringify({ use_gemini: true })
                });

                const aiInfo = res.ai_model_used ? ` (Model: ${res.ai_model_used})` : " (Deterministic Engine)";
                showToast("Timetable Regenerated", `Intelligently curated for active courses, backlogs & certs${aiInfo}.`, "success");
                await loadPlanner();
            } catch (err) {
                showToast("Curation Error", err.message, "warning");
            } finally {
                btnRegenerate.disabled = false;
                btnRegenerate.innerHTML = orig;
            }
        });
    }

    // Add Session Modal
    if (btnAddTask && modalAddTask) {
        btnAddTask.addEventListener("click", () => modalAddTask.classList.add("open", "active"));
    }

    document.querySelectorAll(".modal-close-btn, .modal-cancel-btn").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".modal-overlay").forEach(m => m.classList.remove("open", "active"));
        });
    });

    if (formAddTask) {
        formAddTask.addEventListener("submit", async (e) => {
            e.preventDefault();
            const title = document.getElementById("new-task-title").value.trim();
            const subject = document.getElementById("new-task-subject").value;
            const day = document.getElementById("new-task-day").value;
            const priority = document.getElementById("new-task-priority").value;
            const time = document.getElementById("new-task-time").value;

            if (!title) return;

            const isBacklog = subject.includes("BACKLOG") || state.backlogs.some(b => b.code === subject);
            const isCert = (subject === "CAREER");

            try {
                await apiFetch("/planner/tasks", {
                    method: "POST",
                    body: JSON.stringify({
                        title: title,
                        subject_code: subject,
                        day: day,
                        priority: priority,
                        time: time,
                        duration_hours: 1.5,
                        is_backlog: isBacklog,
                        is_certification: isCert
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
            if (elRebalanceOverlay) elRebalanceOverlay.classList.add("active");
            if (elSimStepText) elSimStepText.textContent = "Analyzing Missed Tasks & Weekend Buffers...";

            setTimeout(async () => {
                try {
                    const res = await apiFetch("/planner/reschedule", { method: "POST" });
                    if (elRebalanceOverlay) elRebalanceOverlay.classList.remove("active");

                    if (res.success) {
                        showToast("Schedule Rebalanced!", res.message, "success");
                        await loadPlanner();
                    } else {
                        showToast("Rebalance Info", res.message || "No tasks needed rebalancing.", "info");
                    }
                } catch (err) {
                    if (elRebalanceOverlay) elRebalanceOverlay.classList.remove("active");
                    showToast("Rebalancing Failed", err.message, "warning");
                }
            }, 800);
        });
    }

    // ==========================================
    // 3. Floating Gemini Copilot Chatbot
    // ==========================================
    function updateTokensDisplay() {
        if (elChatTokensCount) elChatTokensCount.textContent = state.tokensLeft;
        if (elChatTriggerTokensCount) elChatTriggerTokensCount.textContent = state.tokensLeft;

        if (state.tokensLeft <= 0) {
            if (elChatTokensPill) elChatTokensPill.classList.add("exhausted");
            if (elChatTokensExhaustedBanner) elChatTokensExhaustedBanner.style.display = "block";
            if (elChatInput) {
                elChatInput.disabled = true;
                elChatInput.placeholder = "Daily 3/3 questions limit reached. Reset tomorrow.";
            }
            if (btnChatSend) btnChatSend.disabled = true;
        } else {
            if (elChatTokensPill) elChatTokensPill.classList.remove("exhausted");
            if (elChatTokensExhaustedBanner) elChatTokensExhaustedBanner.style.display = "none";
            if (elChatInput) {
                elChatInput.disabled = false;
                elChatInput.placeholder = "Ask Gradebudy about your study schedule...";
            }
            if (btnChatSend) btnChatSend.disabled = false;
        }
    }

    if (btnChatTrigger && popupChatWindow) {
        btnChatTrigger.addEventListener("click", () => {
            popupChatWindow.classList.toggle("minimized");
            if (!popupChatWindow.classList.contains("minimized") && elChatInput) {
                elChatInput.focus();
            }
        });
    }

    if (btnChatClose && popupChatWindow) {
        btnChatClose.addEventListener("click", () => {
            popupChatWindow.classList.add("minimized");
        });
    }

    if (btnChatReset && elChatMessages) {
        btnChatReset.addEventListener("click", async () => {
            if (confirm("Reset conversation history and refresh Gradebudy tokens?")) {
                try {
                    const res = await apiFetch("/copilot/chat/reset", {
                        method: "POST",
                        body: JSON.stringify({ reset_tokens: true })
                    });
                    state.tokensLeft = (res && res.tokens_left !== undefined) ? res.tokens_left : 3;
                    updateTokensDisplay();
                    elChatMessages.innerHTML = `
                        <div class="chat-bubble-wrapper bot">
                            <div class="chat-bubble">
                                <p><strong>Chat reset!</strong> 👋 I'm ready to help you with your courses, backlogs, certifications, and study schedule.</p>
                            </div>
                            <div class="chat-timestamp">Just now • Gradebudy</div>
                        </div>
                    `;
                    showToast("Chat Cleared", "Conversation history and tokens refreshed.", "info");
                } catch (err) {
                    showToast("Reset Failed", err.message, "warning");
                }
            }
        });
    }

    async function sendChatMessage(promptText) {
        const query = (promptText || (elChatInput ? elChatInput.value : "")).trim();
        if (!query || state.isChatSending) return;
        if (state.tokensLeft <= 0) {
            showToast("Limit Reached", "Daily limit of 3 questions reached. Resets tomorrow.", "warning");
            return;
        }

        if (elChatInput) elChatInput.value = "";
        state.isChatSending = true;
        if (btnChatSend) btnChatSend.disabled = true;

        // Append user bubble
        appendChatBubble(query, "user");

        // Typing indicator
        const typingId = "typing-" + Date.now();
        const typingWrapper = document.createElement("div");
        typingWrapper.id = typingId;
        typingWrapper.className = "chat-bubble-wrapper bot";
        typingWrapper.innerHTML = `
            <div class="chat-bubble bot-typing">
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
                <span class="typing-dot"></span>
            </div>
        `;
        if (elChatMessages) {
            elChatMessages.appendChild(typingWrapper);
            elChatMessages.scrollTop = elChatMessages.scrollHeight;
        }

        try {
            const res = await apiFetch("/copilot/chat", {
                method: "POST",
                body: JSON.stringify({ message: query })
            });

            const tEl = document.getElementById(typingId);
            if (tEl) tEl.remove();

            const botReply = (res && (res.reply || res.response)) || (res && res.data && (res.data.reply || res.data.response));

            if (res.success && botReply) {
                const tokensRemaining = (res.tokens_left !== undefined) 
                    ? res.tokens_left 
                    : ((res.data && res.data.tokens_left !== undefined) ? res.data.tokens_left : state.tokensLeft - 1);
                state.tokensLeft = tokensRemaining;
                updateTokensDisplay();
                appendChatBubble(botReply, "bot");
            } else {
                const errMsg = res.error || res.message || "I could not generate an answer at this time. Please try again.";
                appendChatBubble(`⚠️ ${errMsg}`, "bot");
            }
        } catch (err) {
            const tEl = document.getElementById(typingId);
            if (tEl) tEl.remove();
            appendChatBubble(`⚠️ ${err.message || "Failed to communicate with Gradebudy service."}`, "bot");
        } finally {
            state.isChatSending = false;
            updateTokensDisplay();
            if (btnChatSend && state.tokensLeft > 0) btnChatSend.disabled = false;
            if (elChatInput && state.tokensLeft > 0) elChatInput.focus();
        }
    }

    function appendChatBubble(text, sender = "bot") {
        if (!elChatMessages) return;
        const wrapper = document.createElement("div");
        wrapper.className = `chat-bubble-wrapper ${sender}`;
        const content = sender === "bot" ? parseMarkdown(text) : `<p>${escapeHtml(text)}</p>`;
        const senderLabel = sender === "bot" ? "Gradebudy" : "You";

        wrapper.innerHTML = `
            <div class="chat-bubble">
                ${content}
            </div>
            <div class="chat-timestamp">Just now • ${senderLabel}</div>
        `;
        elChatMessages.appendChild(wrapper);
        elChatMessages.scrollTop = elChatMessages.scrollHeight;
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

    document.querySelectorAll(".chat-suggestions-shelf .suggestion-chip").forEach(chip => {
        chip.addEventListener("click", () => {
            const prompt = chip.textContent.trim();
            if (popupChatWindow && popupChatWindow.classList.contains("minimized")) {
                popupChatWindow.classList.remove("minimized");
            }
            sendChatMessage(prompt);
        });
    });

    // ==========================================
    // INITIALIZATION
    // ==========================================
    async function init() {
        await loadAcademicProfile();
        await loadPlanner();
    }

    init();
});
