document.addEventListener("DOMContentLoaded", () => {

    // Current Year
    document.getElementById("current-year").textContent =
        new Date().getFullYear();

    const API_BASE = window.location.protocol.startsWith("http")
        ? `${window.location.origin}/api`
        : "http://127.0.0.1:5001/api";

    const syncChannel = typeof BroadcastChannel !== "undefined" ? new BroadcastChannel("gradewise_academic_sync") : null;

    // SUBJECTS

    const commonSubjects = [

        {
            code: "MTH166",
            name: "Differential Equations and Vector Calculus",
            credits: 4,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 25, id: "ca" },
                { name: "Objective Mid Term", max: 20, id: "mid" },
                { name: "Theory End Term", max: 50, id: "end" }
            ]
        },

        {
            code: "CSE101",
            name: "Computer Programming",
            credits: 4,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 50, id: "ca" },
                { name: "Practical End Term", max: 45, id: "end" }
            ]
        },

        {
            code: "INT306",
            name: "Database Management Systems",
            credits: 4,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 50, id: "ca" },
                { name: "Practical End Term", max: 45, id: "end" }
            ]
        },

        {
            code: "CSE121",
            name: "Orientation to Computing-II",
            credits: 2,
            components: [
                { name: "Attendance", max: 20, id: "att" },
                { name: "Continuous Assessment", max: 50, id: "ca" },
                { name: "Objective End Term", max: 30, id: "end" }
            ]
        },

        {
            code: "CSE320",
            name: "Software Engineering",
            credits: 3,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 25, id: "ca" },
                { name: "Objective Mid Term", max: 20, id: "mid" },
                { name: "Objective End Term", max: 50, id: "end" }
            ]
        },

        {
            code: "PEL",
            name: "Communication Skills",
            credits: 3,
            components: [
                { name: "Attendance", max: 15, id: "att" },
                { name: "Continuous Assessment", max: 30, id: "ca" },
                { name: "Objective Mid Term", max: 15, id: "mid" },
                { name: "Objective End Term", max: 40, id: "end" }
            ]
        }
    ];

    const physicsCycle = [

        {
            code: "PHY110",
            name: "Engineering Physics",
            credits: 3,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 25, id: "ca" },
                { name: "Objective Mid Term", max: 20, id: "mid" },
                { name: "Objective End Term", max: 50, id: "end" }
            ]
        },

        {
            code: "MEC136",
            name: "Engineering Drawing with AutoCAD",
            credits: 4,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 25, id: "ca" },
                { name: "Theory Mid Term", max: 20, id: "mid" },
                { name: "Theory End Term", max: 50, id: "end" }
            ]
        }
    ];

    const mechanicalCycle = [

        {
            code: "ECE249",
            name: "Basic Electrical and Electronics Engineering",
            credits: 3,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 25, id: "ca" },
                { name: "Objective Mid Term", max: 20, id: "mid" },
                { name: "Objective End Term", max: 15, id: "objend" },
                { name: "Theory End Term", max: 35, id: "thend" }
            ]
        },

        {
            code: "ECE279",
            name: "Basic Electrical and Electronics Engineering Laboratory",
            credits: 1,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 45, id: "ca" },
                { name: "Practical End Term", max: 50, id: "end" }
            ]
        },

        {
            code: "CHE110",
            name: "Environmental Studies",
            credits: 2,
            components: [
                { name: "Attendance", max: 5, id: "att" },
                { name: "Continuous Assessment", max: 40, id: "ca" },
                { name: "Objective Mid Term", max: 20, id: "mid" },
                { name: "Objective End Term", max: 35, id: "end" }
            ]
        }
    ];

    // STATE

    const cycleToggle =
        document.getElementById("cycle-toggle");

    const labelPhysics =
        document.getElementById("label-physics");

    const labelMechanical =
        document.getElementById("label-mechanical");

    const subjectsContainer =
        document.getElementById("subjects-container");

    const elTotalCredits =
        document.getElementById("total-credits");

    const elTotalMarks =
        document.getElementById("total-marks");

    const elSgpaValue =
        document.getElementById("sgpa-value");

    const elSgpaCircle =
        document.getElementById("sgpa-circle");

    const elCgpaValue =
        document.getElementById("cgpa-value");

    const elCgpaBar =
        document.getElementById("cgpa-bar");

    const elGradeList =
        document.getElementById("grade-list");

    let currentSubjects = [];

    const actualSem2Marks = {
        "MTH166_att": 4, "MTH166_ca": 18, "MTH166_mid": 14, "MTH166_end": 28,
        "CSE101_att": 5, "CSE101_ca": 38, "CSE101_end": 35,
        "INT306_att": 4, "INT306_ca": 36, "INT306_end": 26,
        "CSE121_att": 18, "CSE121_ca": 42, "CSE121_end": 22,
        "CSE320_att": 4, "CSE320_ca": 16, "CSE320_mid": 12, "CSE320_end": 32,
        "PEL_att": 12, "PEL_ca": 20, "PEL_mid": 8, "PEL_end": 20,
        "PHY110_att": 3, "PHY110_ca": 14, "PHY110_mid": 10, "PHY110_end": 25,
        "MEC136_att": 3, "MEC136_ca": 14, "MEC136_mid": 9, "MEC136_end": 24
    };

    let savedData =
        JSON.parse(localStorage.getItem("cgpa_data")) || {};

    if (Object.keys(savedData).length === 0) {
        savedData = { ...actualSem2Marks };
        localStorage.setItem("cgpa_data", JSON.stringify(savedData));
    }

    // INIT

    function init() {
        if (!cycleToggle) return;

        const savedCycle =
            localStorage.getItem("selected_cycle") || "physics";

        if (savedCycle === "mechanical") {
            cycleToggle.checked = true;
        }

        updateCycleSelection();
    }

    if (cycleToggle) {
        cycleToggle.addEventListener(
            "change",
            updateCycleSelection
        );
    }

    function updateCycleSelection() {

        const isMechanical = cycleToggle.checked;

        if (isMechanical) {

            labelMechanical.classList.add("active");
            labelPhysics.classList.remove("active");

            currentSubjects = [
                ...commonSubjects,
                ...mechanicalCycle
            ];

            localStorage.setItem(
                "selected_cycle",
                "mechanical"
            );

        } else {

            labelPhysics.classList.add("active");
            labelMechanical.classList.remove("active");

            currentSubjects = [
                ...commonSubjects,
                ...physicsCycle
            ];

            localStorage.setItem(
                "selected_cycle",
                "physics"
            );
        }

        renderSubjects();
        calculateAll();
    }

    // RENDER

    function renderSubjects() {

        subjectsContainer.innerHTML = "";

        currentSubjects.forEach((sub) => {

            const maxTotal =
                sub.components.reduce(
                    (sum, c) => sum + c.max,
                    0
                );

            const card = document.createElement("div");

            card.className = "subject-card";

            let componentsHtml = "";

            sub.components.forEach(comp => {

                const inputId =
                    `${sub.code}_${comp.id}`;

                const val =
                    savedData[inputId] !== undefined
                        ? savedData[inputId]
                        : "";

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
                    </div>

                    <div id="grade_${sub.code}">
                        --
                    </div>
                </div>

                <div class="components-grid">
                    ${componentsHtml}
                </div>

                <div class="subject-footer">

                    <div class="progress-container">
                        <div class="progress-bar"
                             id="bar_${sub.code}">
                        </div>
                    </div>

                    <div id="total_${sub.code}">
                        0 / ${maxTotal}
                    </div>

                </div>
            `;

            subjectsContainer.appendChild(card);
        });

        document
            .querySelectorAll(".subject-card input")
            .forEach(input => {

                input.addEventListener("input", (e) => {

                    let val =
                        parseFloat(e.target.value);

                    const max =
                        parseFloat(
                            e.target.getAttribute("data-max")
                        );

                    if (val > max) {
                        e.target.value = max;
                    }

                    if (val < 0) {
                        e.target.value = 0;
                    }

                    savedData[e.target.id] =
                        e.target.value;

                    localStorage.setItem(
                        "cgpa_data",
                        JSON.stringify(savedData)
                    );

                    calculateAll();
                });
            });
    }

    // GRADE LOGIC

    function getGradePoints(p) {

        if (p >= 90) return { grade: "O", points: 10 };
        if (p >= 80) return { grade: "A+", points: 9 };
        if (p >= 70) return { grade: "A", points: 8 };
        if (p >= 60) return { grade: "B+", points: 7 };
        if (p >= 50) return { grade: "B", points: 6 };
        if (p >= 40) return { grade: "C", points: 5 };

        return { grade: "F", points: 0 };
    }

    // CALCULATE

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

            let subTotal = 0;
            let subMax = 0;

            sub.components.forEach(comp => {

                subMax += comp.max;

                const inputId =
                    `${sub.code}_${comp.id}`;

                const val =
                    parseFloat(savedData[inputId]) || 0;

                subTotal += val;
            });

            totalMarksEarned += subTotal;
            totalCredits += sub.credits;

            const percentage =
                (subTotal / subMax) * 100;

            const { grade, points } =
                getGradePoints(percentage);

            document.getElementById(
                `total_${sub.code}`
            ).textContent =
                `${subTotal.toFixed(1)} / ${subMax}`;

            document.getElementById(
                `bar_${sub.code}`
            ).style.width =
                `${percentage}%`;

            document.getElementById(
                `grade_${sub.code}`
            ).textContent =
                grade;

            gradeCounts[grade]++;

            totalWeightedPoints +=
                points * sub.credits;
        });

        const sgpa =
            totalCredits > 0
                ? (
                    totalWeightedPoints /
                    totalCredits
                ).toFixed(2)
                : "0.00";

        elTotalCredits.textContent =
            totalCredits;

        elTotalMarks.textContent =
            totalMarksEarned.toFixed(1);

        elSgpaValue.textContent = sgpa;

        // Cumulative CGPA calculation (Sem 1 + Sem 2)
        let sem1Sgpa = parseFloat(localStorage.getItem("sem1_sgpa"));
        if (isNaN(sem1Sgpa) || sem1Sgpa <= 0) {
            try {
                const prof = JSON.parse(localStorage.getItem("gradewise_profile")) || {};
                sem1Sgpa = parseFloat(prof.sem1_sgpa) || 0;
            } catch (e) {
                sem1Sgpa = 0;
            }
        }
        const sem1Credits = parseFloat(localStorage.getItem("sem1_credits")) || 18.0;

        const sem2Sgpa = parseFloat(sgpa);
        const sem2Credits = totalCredits > 0 ? totalCredits : 27.0;

        const cumCredits = sem1Credits + sem2Credits;
        const cumWeighted = (sem1Sgpa * sem1Credits) + (sem2Sgpa * sem2Credits);
        const cumCgpa = cumCredits > 0 ? (cumWeighted / cumCredits).toFixed(2) : sgpa;

        elCgpaValue.textContent = cumCgpa;

        const elMobileSgpaVal = document.getElementById("mobile-sgpa-val");
        if (elMobileSgpaVal) {
            elMobileSgpaVal.textContent = sgpa;
        }

        elCgpaBar.style.width =
            `${(parseFloat(cumCgpa) / 10) * 100}%`;

        // Automatically store academic results for copilot and cross-page sync
        localStorage.setItem("sem2_sgpa", sgpa);
        localStorage.setItem("sem2_credits", sem2Credits);
        localStorage.setItem("gradewise_current_cgpa", cumCgpa);

        try {
            const profile = JSON.parse(localStorage.getItem("gradewise_profile")) || {};
            profile.sem1_sgpa = sem1Sgpa;
            profile.sem1_credits = sem1Credits;
            profile.sem2_sgpa = sem2Sgpa;
            profile.sem2_credits = sem2Credits;
            profile.current_cgpa = parseFloat(cumCgpa);
            localStorage.setItem("gradewise_profile", JSON.stringify(profile));
        } catch (e) {}

        // Broadcast update to open copilot / other tabs
        if (syncChannel) {
            syncChannel.postMessage({
                source: "sem2",
                sem: 2,
                sgpa: sem2Sgpa,
                credits: sem2Credits,
                cumCgpa: parseFloat(cumCgpa)
            });
        }

        const dashArray =
            (sgpa / 10) * 100;

        elSgpaCircle.setAttribute(
            "stroke-dasharray",
            `${dashArray}, 100`
        );

        elGradeList.innerHTML = "";

        Object.entries(gradeCounts)
            .forEach(([grade, count]) => {

                if (count > 0) {

                    const li =
                        document.createElement("li");

                    li.innerHTML = `
                        <span>${grade}</span>
                        <span>${count}</span>
                    `;

                    elGradeList.appendChild(li);
                }
            });

        triggerCloudSync();
    }

    // CLOUD DATABASE SYNC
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
                    sub.components.forEach(comp => {
                        const inputId = `${sub.code}_${comp.id}`;
                        components[comp.id] = parseFloat(savedData[inputId]) || 0;
                    });
                    const attComp = sub.components.find(c => c.id === "att");
                    let attPct = 85.0;
                    if (attComp && attComp.max > 0) {
                        const attVal = parseFloat(savedData[`${sub.code}_att`]) || 0;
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

                const res = await fetch(`${API_BASE}/academic/semesters/2/sync`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        track_or_cycle: cycleToggle && cycleToggle.checked ? "mechanical" : "physics",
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

    // RESET

    const resetBtn = document.getElementById("reset-btn");
    if (resetBtn) {
        resetBtn.addEventListener("click", async () => {
            if (typeof window !== "undefined" && typeof window.confirm === "function") {
                if (!window.confirm("Are you sure you want to reset all Semester 2 marks?")) return;
            }
            savedData = {};

            localStorage.removeItem("cgpa_data");
            localStorage.removeItem("sem2_sgpa");

            document
                .querySelectorAll("input")
                .forEach(input => {
                    input.value = "";
                });

            if (window.GradeWiseAuth) {
                await window.GradeWiseAuth.resetSemesterOnServer(2);
            }
            calculateAll();
        });
    }

    // PDF EXPORT

    const exportPdfBtn = document.getElementById("export-pdf-btn");
    if (exportPdfBtn) {
        exportPdfBtn.addEventListener("click", () => {

            const { jsPDF } = window.jspdf;

            const doc =
                new jsPDF("p", "mm", "a4");

            const btn =
                document.getElementById(
                    "export-pdf-btn"
                );

            const originalText =
                btn.innerHTML;

            btn.innerHTML =
                '<i class="fas fa-spinner fa-spin"></i> Generating...';

            btn.disabled = true;

            try {

                let y = 20;

                // HEADER

                doc.setFillColor(47, 133, 90);

                doc.rect(
                    0,
                    0,
                    210,
                    35,
                    "F"
                );

                doc.setTextColor(
                    255,
                    255,
                    255
                );

                doc.setFontSize(22);

                doc.setFont(
                    "helvetica",
                    "bold"
                );

                doc.text(
                    "LPU Semester Academic Report",
                    14,
                    18
                );

                doc.setFontSize(11);

                doc.setFont(
                    "helvetica",
                    "normal"
                );

                doc.text(
                    "Generated by GradeWise AI",
                    14,
                    27
                );

                y = 45;

                // SUBJECTS

                currentSubjects.forEach(sub => {

                    let subTotal = 0;
                    let subMax = 0;

                    sub.components.forEach(comp => {

                        const inputId =
                            `${sub.code}_${comp.id}`;

                        const val =
                            parseFloat(
                                savedData[inputId]
                            ) || 0;

                        subTotal += val;
                        subMax += comp.max;
                    });

                    const percentage =
                        (subTotal / subMax) * 100;

                    const { grade } =
                        getGradePoints(
                            percentage
                        );

                    if (y > 240) {
                        doc.addPage();
                        y = 20;
                    }

                    doc.setFillColor(
                        245,
                        245,
                        245
                    );

                    doc.roundedRect(
                        12,
                        y - 5,
                        186,
                        40,
                        3,
                        3,
                        "F"
                    );

                    doc.setTextColor(
                        0,
                        0,
                        0
                    );

                    doc.setFont(
                        "helvetica",
                        "bold"
                    );

                    doc.setFontSize(13);

                    doc.text(
                        `${sub.code} - ${sub.name}`,
                        18,
                        y + 2
                    );

                    doc.setFontSize(10);

                    doc.text(
                        `Credits: ${sub.credits} | Grade: ${grade}`,
                        18,
                        y + 8
                    );

                    y += 16;

                    doc.setFont(
                        "helvetica",
                        "normal"
                    );

                    sub.components.forEach(comp => {

                        const inputId =
                            `${sub.code}_${comp.id}`;

                        const val =
                            parseFloat(
                                savedData[inputId]
                            ) || 0;

                        doc.text(
                            `${comp.name}`,
                            20,
                            y
                        );

                        doc.text(
                            `${val} / ${comp.max}`,
                            150,
                            y
                        );

                        y += 5;
                    });

                    doc.setFont(
                        "helvetica",
                        "bold"
                    );

                    doc.text(
                        `Total: ${subTotal.toFixed(1)} / ${subMax}`,
                        20,
                        y + 2
                    );

                    y += 12;
                });

                // SUMMARY

                if (y > 240) {

                    doc.addPage();

                    y = 20;
                }

                const totalCredits =
                    document.getElementById(
                        "total-credits"
                    ).textContent;

                const totalMarks =
                    document.getElementById(
                        "total-marks"
                    ).textContent;

                const sgpa =
                    document.getElementById(
                        "sgpa-value"
                    ).textContent;

                doc.setFillColor(
                    47,
                    133,
                    90
                );

                doc.roundedRect(
                    12,
                    y,
                    186,
                    40,
                    4,
                    4,
                    "F"
                );

                doc.setTextColor(
                    255,
                    255,
                    255
                );

                doc.setFontSize(18);

                doc.setFont(
                    "helvetica",
                    "bold"
                );

                doc.text(
                    "Academic Summary",
                    18,
                    y + 10
                );

                doc.setFontSize(12);

                doc.setFont(
                    "helvetica",
                    "normal"
                );

                doc.text(
                    `Total Credits : ${totalCredits}`,
                    18,
                    y + 22
                );

                doc.text(
                    `Total Marks : ${totalMarks}`,
                    18,
                    y + 30
                );

                doc.text(
                    `Expected SGPA : ${sgpa}`,
                    110,
                    y + 22
                ); 

                // FOOTER

                doc.setTextColor(
                    120,
                    120,
                    120
                );

                doc.setFontSize(9);

                doc.text(
                    `Generated on ${new Date().toLocaleString()}`,
                    14,
                    290
                );

                // SAVE PDF

                doc.save(
                    "LPU_Semester_Report.pdf"
                );

            } catch (e) {

                console.error(e);

                alert(
                    "Failed to generate PDF"
                );

            } finally {

                btn.innerHTML =
                    originalText;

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

    // Listen for cross-page academic updates (e.g. from Sem 1 or Copilot modal)
    if (syncChannel) {
        syncChannel.onmessage = (event) => {
            const data = event.data;
            if (data && (data.source === "sem1" || data.source === "copilot")) {
                calculateAll();
            }
        };
    }

    window.addEventListener("storage", (e) => {
        if (e.key === "sem1_sgpa" || e.key === "cgpa_data_sem1" || e.key === "gradewise_profile") {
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
