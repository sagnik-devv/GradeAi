document.addEventListener("DOMContentLoaded", () => {

    // Current Year in footer
    const curYear = document.getElementById("current-year");
    if (curYear) curYear.textContent = new Date().getFullYear();

    const API_BASE = window.location.protocol.startsWith("http")
        ? `${window.location.origin}/api`
        : "http://127.0.0.1:5001/api";

    const syncChannel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("gradewise_academic_sync") : null;

    // ==========================================
    // SEMESTER 3 SUBJECTS (LPU 226271 Portal Spec)
    // Matches UMS 'View Marks' breakdown exactly
    // Supports: CSE AI & ML (CSE276) & CSE Core (CSE423)
    // Total Credits: 25.0
    // ==========================================

    const commonSubjects = [
        {
            code: "CSE202",
            name: "Object Oriented Programming",
            credits: 4,
            components: [
                { name: "Attendance Marks", rawMax: 5, weight: 5, id: "att" },
                { name: "Continuous Assessment", rawMax: 100, weight: 35, id: "ca" },
                { name: "Objective Type Mid Term", rawMax: 30, weight: 15, id: "mid" },
                { name: "Practical End Term", rawMax: 100, weight: 25, id: "pracend" },
                { name: "Theory End Term", rawMax: 40, weight: 20, id: "thend" }
            ]
        },
        {
            code: "CSE205",
            name: "Data Structures and Algorithms",
            credits: 4,
            components: [
                { name: "Attendance Marks", rawMax: 5, weight: 5, id: "att" },
                { name: "Continuous Assessment", rawMax: 100, weight: 35, id: "ca" },
                { name: "Objective Type Mid Term", rawMax: 30, weight: 15, id: "mid" },
                { name: "Practical End Term", rawMax: 100, weight: 25, id: "pracend" },
                { name: "Theory End Term", rawMax: 40, weight: 20, id: "thend" }
            ]
        },
        {
            code: "CSE306",
            name: "Computer Networks",
            credits: 3,
            components: [
                { name: "Attendance Marks", rawMax: 5, weight: 5, id: "att" },
                { name: "Continuous Assessment", rawMax: 100, weight: 25, id: "ca" },
                { name: "Objective Type End Term", rawMax: 60, weight: 50, id: "end" },
                { name: "Objective Type Mid Term", rawMax: 30, weight: 20, id: "mid" }
            ]
        },
        {
            code: "MTH401",
            name: "Discrete Mathematics",
            credits: 4,
            components: [
                { name: "Attendance Marks", rawMax: 5, weight: 5, id: "att" },
                { name: "Continuous Assessment", rawMax: 100, weight: 25, id: "ca" },
                { name: "Objective Type Mid Term", rawMax: 30, weight: 20, id: "mid" },
                { name: "Theory End Term", rawMax: 40, weight: 50, id: "thend" }
            ]
        },
        {
            code: "PEL134",
            name: "Upper Intermediate Communication Skills-II",
            credits: 3,
            components: [
                { name: "Attendance Marks", rawMax: 5, weight: 15, id: "att" },
                { name: "Continuous Assessment", rawMax: 100, weight: 30, id: "ca" },
                { name: "Practical Mid Term", rawMax: 50, weight: 15, id: "mid" },
                { name: "Practical End Term", rawMax: 100, weight: 40, id: "end" }
            ]
        },
        {
            code: "INT335",
            name: "Design Thinking",
            credits: 2,
            components: [
                { name: "Attendance Marks", rawMax: 5, weight: 5, id: "att" },
                { name: "Continuous Assessment", rawMax: 100, weight: 25, id: "ca" },
                { name: "Objective Type End Term", rawMax: 60, weight: 50, id: "end" },
                { name: "Objective Type Mid Term", rawMax: 30, weight: 20, id: "mid" }
            ]
        },
        {
            code: "GEN231",
            name: "Community Development Project",
            credits: 2,
            components: [
                { name: "Project End Term Practical", rawMax: 100, weight: 100, id: "proj" }
            ]
        }
    ];

    // CSE AI & ML Specialization Track (CSE276)
    const aimlSpecific = [
        {
            code: "CSE276",
            name: "Artificial Intelligence Foundations",
            credits: 3,
            components: [
                { name: "Attendance Marks", rawMax: 5, weight: 5, id: "att" },
                { name: "Continuous Assessment", rawMax: 100, weight: 25, id: "ca" },
                { name: "Objective Type Mid Term", rawMax: 30, weight: 20, id: "mid" },
                { name: "Theory End Term", rawMax: 40, weight: 50, id: "thend" }
            ]
        }
    ];

    // CSE Core Specialization Track (CSE423)
    const coreSpecific = [
        {
            code: "CSE423",
            name: "Virtualization and Cloud Computing",
            credits: 3,
            components: [
                { name: "Attendance Marks", rawMax: 5, weight: 5, id: "att" },
                { name: "Continuous Assessment", rawMax: 100, weight: 25, id: "ca" },
                { name: "Objective Type End Term", rawMax: 60, weight: 50, id: "end" },
                { name: "Objective Type Mid Term", rawMax: 30, weight: 20, id: "mid" }
            ]
        }
    ];

    // ==========================================
    // DOM ELEMENTS & APPLICATION STATE
    // ==========================================

    const trackToggle = document.getElementById("track-toggle");
    const labelAiml = document.getElementById("label-aiml");
    const labelCore = document.getElementById("label-core");
    const modeRawBtn = document.getElementById("mode-raw-btn");
    const modeWeightBtn = document.getElementById("mode-weight-btn");
    const subjectsContainer = document.getElementById("subjects-container");

    const elTotalCredits = document.getElementById("total-credits");
    const elTotalMarks = document.getElementById("total-marks");
    const elSgpaValue = document.getElementById("sgpa-value");
    const elSgpaCircle = document.getElementById("sgpa-circle");
    const elCgpaValue = document.getElementById("cgpa-value");
    const elCgpaBar = document.getElementById("cgpa-bar");
    const elGradeList = document.getElementById("grade-list");
    const elMobileSgpaVal = document.getElementById("mobile-sgpa-val");

    let currentSubjects = [];
    // Input mode: "raw" (marks as on UMS e.g. /100, /30, /40) or "weight" (final weightage e.g. /35, /15, /20)
    let inputMode = localStorage.getItem("input_mode_sem3") || "raw";
    let savedData = JSON.parse(localStorage.getItem("cgpa_data_sem3")) || {};

    // ==========================================
    // INITIALIZATION & TRACK SWITCHING
    // ==========================================

    function init() {
        // Restore input mode
        updateInputModeUI();

        // Restore track selection
        const savedTrack = localStorage.getItem("selected_track_sem3") || "aiml";
        if (trackToggle) {
            trackToggle.checked = (savedTrack === "core");
        }
        updateTrackSelection();
    }

    if (trackToggle) {
        trackToggle.addEventListener("change", updateTrackSelection);
    }

    if (modeRawBtn) {
        modeRawBtn.addEventListener("click", () => {
            inputMode = "raw";
            localStorage.setItem("input_mode_sem3", "raw");
            updateInputModeUI();
            renderSubjects();
            calculateAll();
        });
    }

    if (modeWeightBtn) {
        modeWeightBtn.addEventListener("click", () => {
            inputMode = "weight";
            localStorage.setItem("input_mode_sem3", "weight");
            updateInputModeUI();
            renderSubjects();
            calculateAll();
        });
    }

    function updateInputModeUI() {
        if (!modeRawBtn || !modeWeightBtn) return;
        if (inputMode === "raw") {
            modeRawBtn.classList.add("active");
            modeRawBtn.style.background = "white";
            modeRawBtn.style.color = "var(--color-almost-black)";
            modeRawBtn.style.boxShadow = "0 1px 3px rgba(0,0,0,0.1)";

            modeWeightBtn.classList.remove("active");
            modeWeightBtn.style.background = "transparent";
            modeWeightBtn.style.color = "#64748b";
            modeWeightBtn.style.boxShadow = "none";
        } else {
            modeWeightBtn.classList.add("active");
            modeWeightBtn.style.background = "white";
            modeWeightBtn.style.color = "var(--color-almost-black)";
            modeWeightBtn.style.boxShadow = "0 1px 3px rgba(0,0,0,0.1)";

            modeRawBtn.classList.remove("active");
            modeRawBtn.style.background = "transparent";
            modeRawBtn.style.color = "#64748b";
            modeRawBtn.style.boxShadow = "none";
        }
    }

    function updateTrackSelection() {
        const isCore = trackToggle && trackToggle.checked;

        if (isCore) {
            if (labelCore) labelCore.classList.add("active");
            if (labelAiml) labelAiml.classList.remove("active");

            currentSubjects = [
                ...commonSubjects,
                ...coreSpecific
            ];
            localStorage.setItem("selected_track_sem3", "core");
        } else {
            if (labelAiml) labelAiml.classList.add("active");
            if (labelCore) labelCore.classList.remove("active");

            currentSubjects = [
                ...commonSubjects,
                ...aimlSpecific
            ];
            localStorage.setItem("selected_track_sem3", "aiml");
        }

        renderSubjects();
        calculateAll();
    }

    // ==========================================
    // RENDER SUBJECT CARDS
    // ==========================================

    function renderSubjects() {
        if (!subjectsContainer) return;
        subjectsContainer.innerHTML = "";

        currentSubjects.forEach((sub) => {
            const card = document.createElement("div");
            card.className = "subject-card";

            let componentsHtml = "";

            sub.components.forEach(comp => {
                const inputId = `sem3_${sub.code}_${comp.id}`;
                const val = savedData[inputId] !== undefined ? savedData[inputId] : "";

                const inputMax = inputMode === "raw" ? comp.rawMax : comp.weight;
                const labelText = comp.name;

                // Live calculated conversion badge
                let conversionBadgeHtml = "";
                if (val !== "" && !isNaN(val)) {
                    const numVal = parseFloat(val);
                    if (inputMode === "raw") {
                        const calculatedWeight = comp.rawMax > 0 ? (numVal / comp.rawMax) * comp.weight : 0;
                        conversionBadgeHtml = `<span class="comp-weight-badge" style="font-size: 11px; font-weight: 700; color: #15803d; background: #dcfce7; padding: 2px 6px; border-radius: 4px; margin-top: 4px; display: inline-block;">Weightage: ${calculatedWeight.toFixed(1)} / ${comp.weight}</span>`;
                    } else {
                        const calculatedRaw = comp.weight > 0 ? (numVal / comp.weight) * comp.rawMax : 0;
                        conversionBadgeHtml = `<span class="comp-weight-badge" style="font-size: 11px; font-weight: 700; color: #1e40af; background: #eff6ff; padding: 2px 6px; border-radius: 4px; margin-top: 4px; display: inline-block;">Raw: ${calculatedRaw.toFixed(1)} / ${comp.rawMax}</span>`;
                    }
                } else {
                    conversionBadgeHtml = inputMode === "raw"
                        ? `<span style="font-size: 10.5px; color: #94a3b8;">Max Weight: ${comp.weight}%</span>`
                        : `<span style="font-size: 10.5px; color: #94a3b8;">Max Raw: ${comp.rawMax}</span>`;
                }

                componentsHtml += `
                    <div class="input-group">
                        <label style="display: flex; justify-content: space-between; align-items: center;">
                            <span>${labelText}</span>
                        </label>
                        <div class="input-wrapper">
                            <input
                                type="number"
                                id="${inputId}"
                                data-raw-max="${comp.rawMax}"
                                data-weight="${comp.weight}"
                                data-input-mode="${inputMode}"
                                value="${val}"
                                min="0"
                                max="${inputMax}"
                                step="any"
                                placeholder="0"
                            >
                            <span class="input-max">/ ${inputMax}</span>
                        </div>
                        <div id="badge_${inputId}">${conversionBadgeHtml}</div>
                    </div>
                `;
            });

            card.innerHTML = `
                <div class="subject-header">
                    <div>
                        <h3 style="margin-bottom: 2px;">${sub.code}</h3>
                        <p style="font-size: 13px; color: var(--color-silver); margin: 0 0 6px 0;">${sub.name}</p>
                        <span style="font-size: 11px; font-weight: 800; background: #f3e8ff; color: var(--color-grape-soda); padding: 2px 8px; border-radius: 6px;">
                            ${sub.credits}.0 Credits
                        </span>
                    </div>
                    <div style="text-align: right;">
                        <div id="grade_${sub.code}" style="font-family: var(--font-feather); font-size: 26px; color: var(--color-duo-green);">
                            --
                        </div>
                        <span style="font-size: 10.5px; font-weight: 700; color: var(--color-silver);">Estimated Grade</span>
                    </div>
                </div>

                <div class="components-grid">
                    ${componentsHtml}
                </div>

                <div class="subject-footer">
                    <div class="progress-container">
                        <div class="progress-bar" id="bar_${sub.code}"></div>
                    </div>
                    <div id="total_${sub.code}" style="font-weight: 800;">
                        0.0 / 100
                    </div>
                </div>
            `;

            subjectsContainer.appendChild(card);
        });

        // Attach input listeners
        document.querySelectorAll(".subject-card input").forEach(input => {
            input.addEventListener("input", (e) => {
                const target = e.target;
                const rawMax = parseFloat(target.getAttribute("data-raw-max"));
                const weight = parseFloat(target.getAttribute("data-weight"));
                const currentMax = inputMode === "raw" ? rawMax : weight;

                let val = parseFloat(target.value);
                if (val > currentMax) {
                    target.value = currentMax;
                    val = currentMax;
                }
                if (val < 0) {
                    target.value = 0;
                    val = 0;
                }

                savedData[target.id] = target.value;
                localStorage.setItem("cgpa_data_sem3", JSON.stringify(savedData));

                // Update badge
                const badgeEl = document.getElementById(`badge_${target.id}`);
                if (badgeEl) {
                    if (target.value !== "" && !isNaN(val)) {
                        if (inputMode === "raw") {
                            const calculatedWeight = rawMax > 0 ? (val / rawMax) * weight : 0;
                            badgeEl.innerHTML = `<span class="comp-weight-badge" style="font-size: 11px; font-weight: 700; color: #15803d; background: #dcfce7; padding: 2px 6px; border-radius: 4px; margin-top: 4px; display: inline-block;">Weightage: ${calculatedWeight.toFixed(1)} / ${weight}</span>`;
                        } else {
                            const calculatedRaw = weight > 0 ? (val / weight) * rawMax : 0;
                            badgeEl.innerHTML = `<span class="comp-weight-badge" style="font-size: 11px; font-weight: 700; color: #1e40af; background: #eff6ff; padding: 2px 6px; border-radius: 4px; margin-top: 4px; display: inline-block;">Raw: ${calculatedRaw.toFixed(1)} / ${rawMax}</span>`;
                        }
                    } else {
                        badgeEl.innerHTML = inputMode === "raw"
                            ? `<span style="font-size: 10.5px; color: #94a3b8;">Max Weight: ${weight}%</span>`
                            : `<span style="font-size: 10.5px; color: #94a3b8;">Max Raw: ${rawMax}</span>`;
                    }
                }

                calculateAll();
            });
        });
    }

    // ==========================================
    // LPU GRADING LOGIC (Official 10-Point Scale)
    // ==========================================

    function getGradePoints(percentage) {
        if (percentage >= 90) return { grade: "O", points: 10 };
        if (percentage >= 80) return { grade: "A+", points: 9 };
        if (percentage >= 70) return { grade: "A", points: 8 };
        if (percentage >= 60) return { grade: "B+", points: 7 };
        if (percentage >= 50) return { grade: "B", points: 6 };
        if (percentage >= 40) return { grade: "C", points: 5 };
        return { grade: "F", points: 0 };
    }

    // ==========================================
    // CALCULATE ALL MARKS, SGPA & CGPA
    // ==========================================

    function calculateAll() {
        let totalCredits = 0;
        let totalWeightedPoints = 0;
        let totalMarksEarned = 0;

        let gradeCounts = {
            O: 0,
            "A+": 0,
            A: 0,
            "B+": 0,
            B: 0,
            C: 0,
            F: 0
        };

        currentSubjects.forEach(sub => {
            let subWeightedTotal = 0;

            sub.components.forEach(comp => {
                const inputId = `sem3_${sub.code}_${comp.id}`;
                const rawVal = parseFloat(savedData[inputId]);

                if (!isNaN(rawVal) && rawVal > 0) {
                    if (inputMode === "raw") {
                        const weightedComponent = comp.rawMax > 0 ? (rawVal / comp.rawMax) * comp.weight : 0;
                        subWeightedTotal += weightedComponent;
                    } else {
                        subWeightedTotal += rawVal;
                    }
                }
            });

            // Total weightage per subject is 100
            const percentage = Math.min(100, Math.max(0, subWeightedTotal));
            const { grade, points } = getGradePoints(percentage);

            totalMarksEarned += percentage;
            totalCredits += sub.credits;

            const totalEl = document.getElementById(`total_${sub.code}`);
            if (totalEl) totalEl.textContent = `${percentage.toFixed(1)} / 100`;

            const barEl = document.getElementById(`bar_${sub.code}`);
            if (barEl) barEl.style.width = `${percentage}%`;

            const gradeEl = document.getElementById(`grade_${sub.code}`);
            if (gradeEl) {
                gradeEl.textContent = percentage > 0 ? grade : "--";
                if (grade === "O" || grade === "A+") gradeEl.style.color = "#16a34a";
                else if (grade === "A" || grade === "B+") gradeEl.style.color = "#2563eb";
                else if (grade === "B" || grade === "C") gradeEl.style.color = "#d97706";
                else gradeEl.style.color = "#dc2626";
            }

            if (percentage > 0) {
                gradeCounts[grade]++;
            }

            totalWeightedPoints += points * sub.credits;
        });

        const sgpa = totalCredits > 0 ? (totalWeightedPoints / totalCredits).toFixed(2) : "0.00";

        if (elTotalCredits) elTotalCredits.textContent = totalCredits;
        if (elTotalMarks) elTotalMarks.textContent = totalMarksEarned.toFixed(1);
        if (elSgpaValue) elSgpaValue.textContent = sgpa;
        if (elMobileSgpaVal) elMobileSgpaVal.textContent = sgpa;

        if (elSgpaCircle) {
            const dashArray = (parseFloat(sgpa) / 10) * 100;
            elSgpaCircle.setAttribute("stroke-dasharray", `${dashArray}, 100`);
        }

        // Calculate Cumulative CGPA including Sem 1 (18 cr) and Sem 2 (27 cr)
        updateCumulativeCgpa(parseFloat(sgpa), totalCredits);

        // Grade list breakdown
        if (elGradeList) {
            elGradeList.innerHTML = "";
            let hasAny = false;
            Object.entries(gradeCounts).forEach(([grade, count]) => {
                if (count > 0) {
                    hasAny = true;
                    const li = document.createElement("li");
                    li.innerHTML = `<span>Grade ${grade}</span><span style="font-weight: 800;">${count} Course${count > 1 ? "s" : ""}</span>`;
                    elGradeList.appendChild(li);
                }
            });
            if (!hasAny) {
                elGradeList.innerHTML = '<li style="justify-content: center; color: var(--color-silver);">Enter marks to view grades</li>';
            }
        }

        // Auto-sync with cloud backend
        triggerCloudSync();
    }

    // Cumulative CGPA calculation
    function updateCumulativeCgpa(currentSemSgpa, currentSemCredits) {
        // Read historical SGPAs if recorded
        const profile = JSON.parse(localStorage.getItem("gradewise_profile")) || {};

        let sem1Sgpa = parseFloat(localStorage.getItem("sem1_sgpa")) || parseFloat(profile.sem1_sgpa) || 0;
        let sem2Sgpa = parseFloat(localStorage.getItem("sem2_sgpa")) || parseFloat(profile.sem2_sgpa) || 0;

        const sem1Cr = parseFloat(localStorage.getItem("sem1_credits")) || 18.0;
        const sem2Cr = parseFloat(localStorage.getItem("sem2_credits")) || 27.0;

        let totalWeighted = (sem1Sgpa * sem1Cr) + (sem2Sgpa * sem2Cr);
        let totalCr = sem1Cr + sem2Cr;

        if (currentSemSgpa > 0) {
            totalWeighted += (currentSemSgpa * currentSemCredits);
            totalCr += currentSemCredits;
        }

        const cumCgpa = totalCr > 0 ? (totalWeighted / totalCr).toFixed(2) : currentSemSgpa.toFixed(2);

        if (elCgpaValue) elCgpaValue.textContent = cumCgpa;
        if (elCgpaBar) elCgpaBar.style.width = `${(parseFloat(cumCgpa) / 10) * 100}%`;
    }

    // ==========================================
    // CLOUD DATABASE SYNC
    // ==========================================
    let syncTimer = null;
    function triggerCloudSync() {
        clearTimeout(syncTimer);
        syncTimer = setTimeout(async () => {
            const statusEl = document.getElementById("cloud-sync-status");
            if (statusEl) {
                statusEl.innerHTML = '<i class="fas fa-arrows-rotate fa-spin" style="color: var(--color-silver);"></i> Syncing...';
            }

            try {
                const subjectsPayload = currentSubjects.map(sub => {
                    const components = {};
                    let subWeightedTotal = 0;

                    sub.components.forEach(comp => {
                        const inputId = `sem3_${sub.code}_${comp.id}`;
                        const rawVal = parseFloat(savedData[inputId]);
                        if (!isNaN(rawVal) && rawVal > 0) {
                            const weightVal = inputMode === "raw" && comp.rawMax > 0
                                ? (rawVal / comp.rawMax) * comp.weight
                                : rawVal;
                            components[comp.id] = weightVal;
                            subWeightedTotal += weightVal;
                        } else {
                            components[comp.id] = 0;
                        }
                    });

                    return {
                        code: sub.code,
                        name: sub.name,
                        credits: sub.credits,
                        components: components,
                        max_marks: 100,
                        marks_earned: subWeightedTotal
                    };
                });

                const res = await fetch(`${API_BASE}/academic/semesters/3/sync`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        track_or_cycle: trackToggle && trackToggle.checked ? "core" : "aiml",
                        subjects: subjectsPayload
                    })
                });

                if (res.ok) {
                    if (statusEl) {
                        statusEl.innerHTML = '<i class="fas fa-cloud-arrow-up" style="color: var(--color-duo-green);"></i> Cloud Synced';
                    }
                } else {
                    if (statusEl) {
                        statusEl.innerHTML = '<i class="fas fa-laptop" style="color: var(--color-silver);"></i> Saved Locally';
                    }
                }
            } catch (err) {
                if (statusEl) {
                    statusEl.innerHTML = '<i class="fas fa-laptop" style="color: var(--color-silver);"></i> Saved Locally';
                }
            }
        }, 600);
    }

    // ==========================================
    // RESET BUTTONS
    // ==========================================

    const resetBtn = document.getElementById("reset-btn");
    if (resetBtn) {
        resetBtn.addEventListener("click", async () => {
            if (typeof window !== "undefined" && typeof window.confirm === "function") {
                if (!window.confirm("Are you sure you want to reset all Semester 3 marks?")) return;
            }
            savedData = {};
            localStorage.removeItem("cgpa_data_sem3");
            localStorage.removeItem("sem3_sgpa");
            document.querySelectorAll(".subject-card input").forEach(input => {
                input.value = "";
            });
            document.querySelectorAll(".comp-weight-badge").forEach(b => b.remove());
            if (window.GradeWiseAuth) {
                await window.GradeWiseAuth.resetSemesterOnServer(3);
            }
            calculateAll();
        });
    }

    // ==========================================
    // ACADEMIC REPORT PDF EXPORT (jsPDF)
    // ==========================================

    const exportPdfBtn = document.getElementById("export-pdf-btn");
    if (exportPdfBtn) {
        exportPdfBtn.addEventListener("click", () => {
            if (!window.jspdf) {
                alert("PDF library is loading. Please try again in a moment.");
                return;
            }
            const { jsPDF } = window.jspdf;
            const doc = new jsPDF("p", "mm", "a4");
            const btn = document.getElementById("export-pdf-btn");
            const originalText = btn.innerHTML;

            btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Generating...';
            btn.disabled = true;

            try {
                let y = 20;

                // HEADER
                doc.setFillColor(107, 33, 168);
                doc.rect(0, 0, 210, 36, "F");

                doc.setTextColor(255, 255, 255);
                doc.setFontSize(20);
                doc.setFont("helvetica", "bold");
                const trackName = trackToggle && trackToggle.checked ? "CSE Core Track (CSE423)" : "CSE AI & ML Track (CSE276)";
                doc.text(`GradeWise • LPU Semester 3 Report`, 14, 18);

                doc.setFontSize(10);
                doc.setFont("helvetica", "normal");
                doc.text(`Specialization: ${trackName} • Total Credits: 25.0`, 14, 25);
                doc.text(`Generated on ${new Date().toLocaleDateString()} ${new Date().toLocaleTimeString()} | Verified Academic Audit`, 14, 31);

                y = 46;

                // SUBJECTS TABLE
                currentSubjects.forEach((sub, idx) => {
                    let subWeightedTotal = 0;

                    sub.components.forEach(comp => {
                        const inputId = `sem3_${sub.code}_${comp.id}`;
                        const rawVal = parseFloat(savedData[inputId]);
                        if (!isNaN(rawVal) && rawVal > 0) {
                            const weightVal = inputMode === "raw" && comp.rawMax > 0
                                ? (rawVal / comp.rawMax) * comp.weight
                                : rawVal;
                            subWeightedTotal += weightVal;
                        }
                    });

                    const percentage = Math.min(100, Math.max(0, subWeightedTotal));
                    const { grade } = getGradePoints(percentage);

                    if (y > 235) {
                        doc.addPage();
                        y = 20;
                    }

                    doc.setFillColor(idx % 2 === 0 ? 248 : 255, idx % 2 === 0 ? 250 : 255, idx % 2 === 0 ? 252 : 255);
                    doc.roundedRect(12, y - 4, 186, 26, 2, 2, "F");
                    doc.setDrawColor(226, 232, 240);
                    doc.roundedRect(12, y - 4, 186, 26, 2, 2, "S");

                    doc.setTextColor(15, 23, 42);
                    doc.setFont("helvetica", "bold");
                    doc.setFontSize(11);
                    doc.text(`${sub.code}: ${sub.name}`, 16, y + 2);

                    doc.setFontSize(9.5);
                    doc.setTextColor(107, 33, 168);
                    doc.text(`Credits: ${sub.credits}.0`, 120, y + 2);
                    doc.setTextColor(22, 101, 52);
                    doc.text(`Score: ${percentage.toFixed(1)} / 100 (Grade ${percentage > 0 ? grade : "--"})`, 145, y + 2);

                    y += 7;
                    doc.setFont("helvetica", "normal");
                    doc.setFontSize(8.5);
                    doc.setTextColor(71, 85, 105);

                    const compSummary = sub.components.map(c => {
                        const val = savedData[`sem3_${sub.code}_${c.id}`];
                        const displayVal = (val !== undefined && val !== "") ? val : "0";
                        return `${c.name}: ${displayVal}/${c.rawMax} (${c.weight}%)`;
                    }).join("  •  ");

                    doc.text(doc.splitTextToSize(compSummary, 178), 16, y + 1);

                    y += 18;
                });

                // SUMMARY FOOTER
                if (y > 225) {
                    doc.addPage();
                    y = 20;
                }

                const totalCredits = (elTotalCredits && elTotalCredits.textContent) || "25";
                const totalMarks = (elTotalMarks && elTotalMarks.textContent) || "0.0";
                const sgpa = (elSgpaValue && elSgpaValue.textContent) || "0.00";
                const cgpa = (elCgpaValue && elCgpaValue.textContent) || sgpa;

                doc.setFillColor(107, 33, 168);
                doc.roundedRect(12, y, 186, 32, 3, 3, "F");

                doc.setTextColor(255, 255, 255);
                doc.setFontSize(14);
                doc.setFont("helvetica", "bold");
                doc.text("Semester 3 Final Performance Summary", 18, y + 9);

                doc.setFontSize(10);
                doc.setFont("helvetica", "normal");
                doc.text(`Total Credits Earned: ${totalCredits}.0`, 18, y + 18);
                doc.text(`Aggregate Marks: ${totalMarks} / 800`, 18, y + 24);

                doc.setFontSize(14);
                doc.setFont("helvetica", "bold");
                doc.text(`Estimated SGPA: ${sgpa} / 10.0`, 110, y + 18);
                doc.setFontSize(10);
                doc.setFont("helvetica", "normal");
                doc.text(`Cumulative CGPA: ${cgpa} / 10.0`, 110, y + 24);

                // Page bottom footer
                doc.setDrawColor(203, 213, 225);
                doc.line(14, 282, 196, 282);
                doc.setTextColor(148, 163, 184);
                doc.setFontSize(8);
                doc.text("GradeWise AI • Academic Progression Audit", 14, 287);

                doc.save(`GradeWise_Semester_3_Report_${trackToggle && trackToggle.checked ? "Core" : "AIML"}.pdf`);

            } catch (e) {
                console.error(e);
                alert("Failed to generate PDF");
            } finally {
                btn.innerHTML = originalText;
                btn.disabled = false;
            }
        });
    }

    // Ensure page loader is hidden
    const pageLoader = document.getElementById("page-loader");
    if (pageLoader) {
        pageLoader.classList.add("hidden");
    }

    // Mobile Actions
    const mobileResetBtn = document.getElementById("reset-btn-mobile");
    if (mobileResetBtn && resetBtn) {
        mobileResetBtn.addEventListener("click", () => resetBtn.click());
    }
    const mobileExportBtn = document.getElementById("export-pdf-btn-mobile");
    if (mobileExportBtn && exportPdfBtn) {
        mobileExportBtn.addEventListener("click", () => exportPdfBtn.click());
    }

    // Listen for cross-page academic updates (e.g. from Sem 1, Sem 2, or Copilot modal)
    if (syncChannel) {
        syncChannel.onmessage = (event) => {
            const data = event.data;
            if (data && (data.source === "sem1" || data.source === "sem2" || data.source === "copilot")) {
                calculateAll();
            }
        };
    }

    window.addEventListener("storage", (e) => {
        if (e.key === "sem1_sgpa" || e.key === "sem2_sgpa" || e.key === "gradewise_profile") {
            calculateAll();
        }
    });

    // RUN
    init();
});

// Hide loader on back-navigation
if (typeof window !== "undefined" && window.addEventListener) {
    window.addEventListener("pageshow", () => {
        const pageLoader = document.getElementById("page-loader");
        if (pageLoader) pageLoader.classList.add("hidden");
    });
}
