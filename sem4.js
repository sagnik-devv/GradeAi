document.addEventListener("DOMContentLoaded", () => {

    // Current Year
    const curYear = document.getElementById("current-year");
    if (curYear) curYear.textContent = new Date().getFullYear();

    const API_BASE = window.location.protocol.startsWith("http")
        ? `${window.location.origin}/api`
        : "http://127.0.0.1:5001/api";

    const syncChannel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("gradewise_academic_sync") : null;

    // ==========================================
    // SEMESTER 4 SUBJECTS (P132-NNP-4-2025)
    // Program: B.Tech (CSE - AI & ML)
    // Total Credits: 25.0
    // ==========================================

    const semester4Subjects = [
        {
            code: "CSE310",
            name: "Programming in Java",
            credits: 4,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 50, id: "ca" },
                { name: "Practical End Term", max: 45, id: "end" }
            ]
        },
        {
            code: "CSE211",
            name: "Computer Organization and Design",
            credits: 4,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 25, id: "ca" },
                { name: "Objective Mid Term", max: 20, id: "mid" },
                { name: "Objective End Term", max: 15, id: "objend" },
                { name: "Theory End Term", max: 35, id: "thend" }
            ]
        },
        {
            code: "MTH302",
            name: "Probability and Statistics",
            credits: 4,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 25, id: "ca" },
                { name: "Objective Mid Term", max: 20, id: "mid" },
                { name: "Objective End Term", max: 15, id: "objend" },
                { name: "Theory End Term", max: 35, id: "thend" }
            ]
        },
        {
            code: "CSE316",
            name: "Operating Systems",
            credits: 3,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 25, id: "ca" },
                { name: "Objective Mid Term", max: 20, id: "mid" },
                { name: "Theory End Term", max: 50, id: "end" }
            ]
        },
        {
            code: "CSE275",
            name: "Optimization Techniques for Machine Learning",
            credits: 3,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 50, id: "ca" },
                { name: "Practical End Term", max: 45, id: "end" }
            ]
        },
        {
            code: "INT255",
            name: "Mathematics Behind Machine Learning",
            credits: 3,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 50, id: "ca" },
                { name: "Practical End Term", max: 45, id: "end" }
            ]
        },
        {
            code: "PEA305",
            name: "Analytical Skills-I",
            credits: 3,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 25, id: "ca" },
                { name: "Objective Mid Term", max: 20, id: "mid" },
                { name: "Objective End Term", max: 50, id: "end" }
            ]
        },
        {
            code: "CSE325",
            name: "Operating Systems Laboratory",
            credits: 1,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 45, id: "ca" },
                { name: "Practical End Term", max: 50, id: "end" }
            ]
        }
    ];

    // ==========================================
    // DOM ELEMENTS & STATE
    // ==========================================

    const subjectsContainer = document.getElementById("subjects-container");
    const elTotalCredits = document.getElementById("total-credits");
    const elTotalMarks = document.getElementById("total-marks");
    const elSgpaValue = document.getElementById("sgpa-value");
    const elSgpaCircle = document.getElementById("sgpa-circle");
    const elCgpaValue = document.getElementById("cgpa-value");
    const elCgpaBar = document.getElementById("cgpa-bar");
    const elGradeList = document.getElementById("grade-list");

    let savedData = JSON.parse(localStorage.getItem("cgpa_data_sem4")) || {};

    // ==========================================
    // RENDER SUBJECTS
    // ==========================================

    function renderSubjects() {
        if (!subjectsContainer) return;
        subjectsContainer.innerHTML = "";

        semester4Subjects.forEach((sub) => {
            const maxTotal = sub.components.reduce((sum, c) => sum + c.max, 0);
            const card = document.createElement("div");
            card.className = "subject-card";

            let componentsHtml = "";

            sub.components.forEach(comp => {
                const inputId = `sem4_${sub.code}_${comp.id}`;
                const val = savedData[inputId] !== undefined ? savedData[inputId] : "";

                componentsHtml += `
                    <div class="input-group">
                        <label>${comp.name}</label>
                        <div class="input-wrapper">
                            <input
                                type="number"
                                id="${inputId}"
                                data-max="${comp.max}"
                                value="${val}"
                                min="0"
                                max="${comp.max}"
                                step="any"
                            >
                            <span class="input-max">/ ${comp.max}</span>
                        </div>
                    </div>
                `;
            });

            card.innerHTML = `
                <div class="subject-header">
                    <div>
                        <h3>${sub.code}</h3>
                        <p>${sub.name}</p>
                        <span style="font-size: 11px; font-weight: 700; color: var(--color-silver);">${sub.credits} Credits</span>
                    </div>
                    <div id="grade_${sub.code}" style="font-family: var(--font-feather); font-size: 24px; color: var(--color-duo-green);">
                        --
                    </div>
                </div>

                <div class="components-grid">
                    ${componentsHtml}
                </div>

                <div class="subject-footer">
                    <div class="progress-container">
                        <div class="progress-bar" id="bar_${sub.code}"></div>
                    </div>
                    <div id="total_${sub.code}">
                        0 / ${maxTotal}
                    </div>
                </div>
            `;

            subjectsContainer.appendChild(card);
        });

        // Input change handlers
        document.querySelectorAll(".subject-card input").forEach(input => {
            input.addEventListener("input", (e) => {
                let val = parseFloat(e.target.value);
                const max = parseFloat(e.target.getAttribute("data-max"));

                if (val > max) e.target.value = max;
                if (val < 0) e.target.value = 0;

                savedData[e.target.id] = e.target.value;
                localStorage.setItem("cgpa_data_sem4", JSON.stringify(savedData));
                calculateAll();
            });
        });
    }

    // ==========================================
    // LPU GRADING LOGIC
    // ==========================================

    function getGradePoints(p) {
        if (p >= 90) return { grade: "O", points: 10 };
        if (p >= 80) return { grade: "A+", points: 9 };
        if (p >= 70) return { grade: "A", points: 8 };
        if (p >= 60) return { grade: "B+", points: 7 };
        if (p >= 50) return { grade: "B", points: 6 };
        if (p >= 40) return { grade: "C", points: 5 };
        return { grade: "F", points: 0 };
    }

    // ==========================================
    // CALCULATE ALL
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

        semester4Subjects.forEach(sub => {
            let subTotal = 0;
            let subMax = 0;

            sub.components.forEach(comp => {
                subMax += comp.max;
                const inputId = `sem4_${sub.code}_${comp.id}`;
                const val = parseFloat(savedData[inputId]) || 0;
                subTotal += val;
            });

            totalMarksEarned += subTotal;
            totalCredits += sub.credits;

            const percentage = subMax > 0 ? (subTotal / subMax) * 100 : 0;
            const { grade, points } = getGradePoints(percentage);

            const totalEl = document.getElementById(`total_${sub.code}`);
            if (totalEl) totalEl.textContent = `${subTotal.toFixed(1)} / ${subMax}`;

            const barEl = document.getElementById(`bar_${sub.code}`);
            if (barEl) barEl.style.width = `${Math.min(100, percentage)}%`;

            const gradeEl = document.getElementById(`grade_${sub.code}`);
            if (gradeEl) gradeEl.textContent = subTotal > 0 ? grade : "--";

            if (subTotal > 0) {
                gradeCounts[grade]++;
            }

            totalWeightedPoints += points * sub.credits;
        });

        const sgpa = totalCredits > 0 ? (totalWeightedPoints / totalCredits).toFixed(2) : "0.00";

        // Read historical SGPAs if recorded
        const profile = JSON.parse(localStorage.getItem("gradewise_profile")) || {};
        let sem1Sgpa = parseFloat(localStorage.getItem("sem1_sgpa")) || parseFloat(profile.sem1_sgpa) || 0;
        let sem2Sgpa = parseFloat(localStorage.getItem("sem2_sgpa")) || parseFloat(profile.sem2_sgpa) || 0;
        let sem3Sgpa = parseFloat(localStorage.getItem("sem3_sgpa")) || parseFloat(profile.sem3_sgpa) || 0;

        const sem1Cr = parseFloat(localStorage.getItem("sem1_credits")) || 18.0;
        const sem2Cr = parseFloat(localStorage.getItem("sem2_credits")) || 27.0;
        const sem3Cr = parseFloat(localStorage.getItem("sem3_credits")) || 25.0;

        let cumWeighted = (sem1Sgpa * sem1Cr) + (sem2Sgpa * sem2Cr) + (sem3Sgpa * sem3Cr);
        let cumCredits = sem1Cr + sem2Cr + sem3Cr;

        if (parseFloat(sgpa) > 0) {
            cumWeighted += (parseFloat(sgpa) * totalCredits);
            cumCredits += totalCredits;
        }

        const cumCgpa = cumCredits > 0 ? (cumWeighted / cumCredits).toFixed(2) : sgpa;

        if (elTotalCredits) elTotalCredits.textContent = totalCredits;
        if (elTotalMarks) elTotalMarks.textContent = totalMarksEarned.toFixed(1);
        if (elSgpaValue) elSgpaValue.textContent = sgpa;
        if (elCgpaValue) elCgpaValue.textContent = cumCgpa;

        const elMobileSgpaVal = document.getElementById("mobile-sgpa-val");
        if (elMobileSgpaVal) elMobileSgpaVal.textContent = sgpa;

        if (elCgpaBar) elCgpaBar.style.width = `${(parseFloat(cumCgpa) / 10) * 100}%`;

        localStorage.setItem("sem4_sgpa", sgpa);
        localStorage.setItem("sem4_credits", totalCredits);
        localStorage.setItem("gradewise_current_cgpa", cumCgpa);

        if (syncChannel) {
            syncChannel.postMessage({
                source: "sem4",
                sem: 4,
                sgpa: parseFloat(sgpa),
                credits: totalCredits,
                cumCgpa: parseFloat(cumCgpa)
            });
        }

        if (elSgpaCircle) {
            const dashArray = (sgpa / 10) * 100;
            elSgpaCircle.setAttribute("stroke-dasharray", `${dashArray}, 100`);
        }

        if (elGradeList) {
            elGradeList.innerHTML = "";
            let hasAny = false;
            Object.entries(gradeCounts).forEach(([grade, count]) => {
                if (count > 0) {
                    hasAny = true;
                    const li = document.createElement("li");
                    li.innerHTML = `<span>${grade}</span><span>${count}</span>`;
                    elGradeList.appendChild(li);
                }
            });
            if (!hasAny) {
                elGradeList.innerHTML = '<li style="justify-content: center; color: var(--color-silver);">Enter marks to view grades</li>';
            }
        }

        triggerCloudSync();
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
                const subjectsPayload = semester4Subjects.map(sub => {
                    const components = {};
                    sub.components.forEach(comp => {
                        const inputId = `sem4_${sub.code}_${comp.id}`;
                        components[comp.id] = parseFloat(savedData[inputId]) || 0;
                    });
                    const attComp = sub.components.find(c => c.id === "att");
                    let attPct = 85.0;
                    if (attComp && attComp.max > 0) {
                        const attVal = parseFloat(savedData[`sem4_${sub.code}_att`]) || 0;
                        attPct = (attVal / attComp.max) * 100.0;
                    }
                    return {
                        code: sub.code,
                        name: sub.name,
                        credits: sub.credits,
                        components: components,
                        max_marks: sub.components.reduce((sum, c) => sum + c.max, 0),
                        attendance_percentage: attPct
                    };
                });

                const res = await fetch(`${API_BASE}/academic/semesters/4/sync`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        track_or_cycle: "standard",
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
    // RESET
    // ==========================================

    const resetBtn = document.getElementById("reset-btn");
    if (resetBtn) {
        resetBtn.addEventListener("click", async () => {
            if (typeof window !== "undefined" && typeof window.confirm === "function") {
                if (!window.confirm("Are you sure you want to reset all Semester 4 marks?")) return;
            }
            savedData = {};
            localStorage.removeItem("cgpa_data_sem4");
            localStorage.removeItem("sem4_sgpa");
            document.querySelectorAll(".subject-card input").forEach(input => {
                input.value = "";
            });
            if (window.GradeWiseAuth) {
                await window.GradeWiseAuth.resetSemesterOnServer(4);
            }
            calculateAll();
        });
    }

    // ==========================================
    // PDF EXPORT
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
                doc.setFillColor(88, 204, 2);
                doc.rect(0, 0, 210, 35, "F");

                doc.setTextColor(255, 255, 255);
                doc.setFontSize(22);
                doc.setFont("helvetica", "bold");
                doc.text("LPU Semester 4 Academic Report", 14, 18);

                doc.setFontSize(11);
                doc.setFont("helvetica", "normal");
                doc.text("Generated by GradeWise AI", 14, 27);

                y = 45;

                // SUBJECTS
                semester4Subjects.forEach(sub => {
                    let subTotal = 0;
                    let subMax = 0;

                    sub.components.forEach(comp => {
                        const inputId = `sem4_${sub.code}_${comp.id}`;
                        const val = parseFloat(savedData[inputId]) || 0;
                        subTotal += val;
                        subMax += comp.max;
                    });

                    const percentage = subMax > 0 ? (subTotal / subMax) * 100 : 0;
                    const { grade } = getGradePoints(percentage);

                    if (y > 240) {
                        doc.addPage();
                        y = 20;
                    }

                    doc.setFillColor(245, 245, 245);
                    doc.roundedRect(12, y - 5, 186, 38, 3, 3, "F");

                    doc.setTextColor(0, 0, 0);
                    doc.setFont("helvetica", "bold");
                    doc.setFontSize(13);
                    doc.text(`${sub.code} - ${sub.name}`, 18, y + 2);

                    doc.setFontSize(10);
                    doc.text(`Credits: ${sub.credits} | Grade: ${grade} | Score: ${subTotal.toFixed(1)} / ${subMax}`, 18, y + 8);

                    y += 15;
                    doc.setFont("helvetica", "normal");

                    sub.components.forEach(comp => {
                        const inputId = `sem4_${sub.code}_${comp.id}`;
                        const val = parseFloat(savedData[inputId]) || 0;
                        doc.text(`${comp.name}: ${val} / ${comp.max}`, 20, y);
                        y += 4.5;
                    });

                    y += 6;
                });

                // SUMMARY
                if (y > 230) {
                    doc.addPage();
                    y = 20;
                }

                const totalCredits = document.getElementById("total-credits").textContent;
                const totalMarks = document.getElementById("total-marks").textContent;
                const sgpa = document.getElementById("sgpa-value").textContent;

                doc.setFillColor(88, 204, 2);
                doc.roundedRect(12, y, 186, 36, 4, 4, "F");

                doc.setTextColor(255, 255, 255);
                doc.setFontSize(18);
                doc.setFont("helvetica", "bold");
                doc.text("4th Semester Academic Summary", 18, y + 10);

                doc.setFontSize(12);
                doc.setFont("helvetica", "normal");
                doc.text(`Total Credits: ${totalCredits}`, 18, y + 20);
                doc.text(`Total Marks: ${totalMarks}`, 18, y + 27);
                doc.text(`Estimated SGPA: ${sgpa}`, 110, y + 20);

                // FOOTER
                doc.setTextColor(120, 120, 120);
                doc.setFontSize(9);
                doc.text(`Generated on ${new Date().toLocaleString()}`, 14, 290);

                doc.save("LPU_Semester_4_Report.pdf");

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

    // Listen for cross-page academic updates
    if (syncChannel) {
        syncChannel.onmessage = (event) => {
            const data = event.data;
            if (data && data.source !== "sem4") {
                calculateAll();
            }
        };
    }

    window.addEventListener("storage", (e) => {
        if (e.key && (e.key.includes("sgpa") || e.key.includes("gradewise"))) {
            calculateAll();
        }
    });

    // RUN
    renderSubjects();
    calculateAll();
});

// Hide loader on back-navigation
if (typeof window !== "undefined" && window.addEventListener) {
    window.addEventListener("pageshow", () => {
        const pageLoader = document.getElementById("page-loader");
        if (pageLoader) pageLoader.classList.add("hidden");
    });
}

