/**
 * GradeWise AI 2.0 — Session Auth Guard, CSRF Helper & Local-to-DB Migration
 * Never stores passwords or auth tokens in localStorage.
 */
(function () {
    "use strict";

    const isCareerSubdir = window.location.pathname.includes("/career/");
    const ROOT_PREFIX = isCareerSubdir ? "../" : "";
    const API_BASE = window.location.protocol.startsWith("http")
        ? `${window.location.origin}/api`
        : "http://127.0.0.1:5001/api";

    let currentUser = null;
    let csrfToken = "";

    // Ensure all /api/* fetch calls across existing modules automatically carry session cookies & CSRF header
    const nativeFetch = window.fetch.bind(window);
    window.fetch = function (input, init = {}) {
        const url = typeof input === "string" ? input : (input && input.url ? input.url : "");
        if (url.includes("/api/")) {
            const nextInit = { ...init, credentials: "include" };
            if (csrfToken && nextInit.method && !["GET", "HEAD", "OPTIONS"].includes(nextInit.method.toUpperCase())) {
                nextInit.headers = {
                    ...(nextInit.headers || {}),
                    "X-CSRF-Token": csrfToken,
                };
            }
            return nativeFetch(input, nextInit);
        }
        return nativeFetch(input, init);
    };

    // Auto-check session on protected pages
    const PUBLIC_PAGES = ["landing.html", "login.html", "register.html"];
    const currentFile = window.location.pathname.split("/").pop() || "index.html";
    if (!PUBLIC_PAGES.includes(currentFile)) {
        document.addEventListener("DOMContentLoaded", () => {
            checkSession(true);
        });
    }

    async function fetchMe() {
        const res = await fetch(`${API_BASE}/auth/me`, { credentials: "include" });
        const json = await res.json();
        if (json.csrf_token) csrfToken = json.csrf_token;
        currentUser = json.authenticated ? json.user : null;
        return json;
    }

    async function checkSession(redirectIfUnauth = true) {
        try {
            const info = await fetchMe();
            if (!info.authenticated && redirectIfUnauth) {
                const next = encodeURIComponent(window.location.pathname.replace(/^\//, "") + window.location.search);
                window.location.replace(`${ROOT_PREFIX}login.html?next=${next}`);
                return null;
            }
            if (info.authenticated && info.user) {
                await hydrateAcademicCacheFromServer();
                maybeOfferLocalMigration(info.user);
            }
            return info.user;
        } catch (_) {
            return null;
        }
    }

    async function logout() {
        try {
            await fetch(`${API_BASE}/auth/logout`, {
                method: "POST",
                credentials: "include",
                headers: { "X-CSRF-Token": csrfToken },
            });
        } catch (_) {}
        window.location.href = `${ROOT_PREFIX}landing.html`;
    }

    function collectLocalAcademicPayload() {
        const semesters = {};
        const keyMap = [
            { sem: 1, dataKey: "cgpa_data_sem1", cycleKey: "selected_cycle_sem1", sgpaKey: "sem1_sgpa", crKey: "sem1_credits" },
            { sem: 2, dataKey: "cgpa_data", cycleKey: "selected_cycle", sgpaKey: "sem2_sgpa", crKey: "sem2_credits" },
            { sem: 3, dataKey: "cgpa_data_sem3", cycleKey: "selected_track_sem3", sgpaKey: "sem3_sgpa", crKey: "sem3_credits" },
            { sem: 4, dataKey: "cgpa_data_sem4", cycleKey: null, sgpaKey: "sem4_sgpa", crKey: "sem4_credits" },
        ];

        keyMap.forEach(({ sem, dataKey, cycleKey, sgpaKey, crKey }) => {
            let rawSubjects = null;
            try {
                rawSubjects = JSON.parse(localStorage.getItem(dataKey) || "null");
            } catch (_) {}

            const sgpa = parseFloat(localStorage.getItem(sgpaKey) || "0");
            const credits = parseFloat(localStorage.getItem(crKey) || "0");
            const cycle = cycleKey ? (localStorage.getItem(cycleKey) || "default") : "default";

            const subjectsList = [];
            if (rawSubjects && typeof rawSubjects === "object") {
                Object.keys(rawSubjects).forEach((code) => {
                    const entry = rawSubjects[code];
                    if (entry && typeof entry === "object") {
                        const comps = {};
                        Object.keys(entry).forEach((k) => {
                            if (k !== "name" && k !== "credits" && k !== "max_marks" && entry[k] !== "" && entry[k] !== null) {
                                const num = parseFloat(entry[k]);
                                if (!isNaN(num)) comps[k] = num;
                            }
                        });
                        if (Object.keys(comps).length > 0) {
                            subjectsList.push({
                                code,
                                name: entry.name || code,
                                credits: parseFloat(entry.credits || 3.0),
                                max_marks: parseFloat(entry.max_marks || 100.0),
                                components: comps,
                            });
                        }
                    }
                });
            }

            if (subjectsList.length > 0 || sgpa > 0) {
                semesters[String(sem)] = {
                    track_or_cycle: cycle,
                    sgpa: sgpa > 0 ? sgpa : null,
                    total_credits: credits > 0 ? credits : null,
                    subjects: subjectsList,
                };
            }
        });

        return Object.keys(semesters).length > 0 ? { semesters } : null;
    }

    function maybeOfferLocalMigration(user) {
        const flagKey = `gw_migrated_user_${user.id}`;
        if (localStorage.getItem(flagKey)) return;

        const payload = collectLocalAcademicPayload();
        if (!payload) {
            localStorage.setItem(flagKey, "none");
            return;
        }
        if (document.getElementById("gw-migration-banner")) return;

        const semCount = Object.keys(payload.semesters).length;
        const banner = document.createElement("div");
        banner.id = "gw-migration-banner";
        banner.style.cssText = [
            "position:fixed", "top:14px", "left:50%", "transform:translateX(-50%)",
            "z-index:2000", "background:#ffffff", "border:2px solid #58cc02",
            "border-radius:14px", "padding:10px 16px", "box-shadow:0 10px 28px rgba(15,23,42,0.16)",
            "display:flex", "align-items:center", "gap:12px", "flex-wrap:wrap",
            "font-family:'Nunito Sans',sans-serif", "font-size:13px", "max-width:92vw"
        ].join(";");

        banner.innerHTML = `
            <span style="font-weight:800;color:#0f172a;">
                <i class="fas fa-database" style="color:#58cc02;"></i>
                Found local marks for ${semCount} semester(s). Import them into your GradeWise account?
            </span>
            <button type="button" id="gw-migrate-import-btn" style="background:#58cc02;color:#fff;border:none;border-radius:999px;padding:6px 14px;font-weight:800;cursor:pointer;">
                Import Marks
            </button>
            <button type="button" id="gw-migrate-dismiss-btn" style="background:#f1f5f9;color:#475569;border:none;border-radius:999px;padding:6px 12px;font-weight:700;cursor:pointer;">
                Dismiss
            </button>
        `;
        document.body.appendChild(banner);

        document.getElementById("gw-migrate-dismiss-btn").addEventListener("click", () => {
            localStorage.setItem(flagKey, "dismissed");
            banner.remove();
        });

        document.getElementById("gw-migrate-import-btn").addEventListener("click", async () => {
            const btn = document.getElementById("gw-migrate-import-btn");
            btn.disabled = true;
            btn.textContent = "Importing...";
            try {
                const res = await fetch(`${API_BASE}/auth/migrate-local`, {
                    method: "POST",
                    credentials: "include",
                    headers: {
                        "Content-Type": "application/json",
                        "X-CSRF-Token": csrfToken,
                    },
                    body: JSON.stringify(payload),
                });
                const json = await res.json();
                if (res.ok && json.success) {
                    localStorage.setItem(flagKey, "done");
                    banner.innerHTML = `<span style="font-weight:800;color:#15803d;"><i class="fas fa-check-circle"></i> Imported successfully! Cumulative CGPA: ${Number(json.current_cgpa || 0).toFixed(2)}</span>`;
                    setTimeout(() => {
                        banner.remove();
                        window.location.reload();
                    }, 1200);
                } else {
                    btn.disabled = false;
                    btn.textContent = "Retry Import";
                }
            } catch (_) {
                btn.disabled = false;
                btn.textContent = "Retry Import";
            }
        });
    }

    async function hydrateAcademicCacheFromServer() {
        try {
            const res = await fetch(`${API_BASE}/academic/semesters`, { credentials: "include" });
            if (!res.ok) return;
            const json = await res.json();
            if (!json.success || !Array.isArray(json.data)) return;

            const semKeyMap = { 1: "cgpa_data_sem1", 2: "cgpa_data", 3: "cgpa_data_sem3", 4: "cgpa_data_sem4" };
            const dbSemNums = new Set(json.data.map(s => s.semester_number));
            [1, 2, 3, 4].forEach((n) => {
                if (!dbSemNums.has(n)) {
                    localStorage.removeItem(`sem${n}_sgpa`);
                    localStorage.removeItem(`sem${n}_credits`);
                    localStorage.removeItem(semKeyMap[n]);
                }
            });
            json.data.forEach((sem) => {
                const n = sem.semester_number;
                if (sem.sgpa > 0) {
                    localStorage.setItem(`sem${n}_sgpa`, Number(sem.sgpa).toFixed(2));
                } else {
                    localStorage.removeItem(`sem${n}_sgpa`);
                }
                if (sem.total_credits > 0) {
                    localStorage.setItem(`sem${n}_credits`, String(sem.total_credits));
                }
                const dataKey = semKeyMap[n];
                if (dataKey && Array.isArray(sem.subjects) && sem.subjects.length > 0) {
                    const cacheObj = {};
                    sem.subjects.forEach((sub) => {
                        if (sub.code && sub.components) {
                            cacheObj[sub.code] = { ...sub.components };
                        }
                    });
                    localStorage.setItem(dataKey, JSON.stringify(cacheObj));
                }
            });
            const cgpaRes = await fetchCgpaFromServer();
            if (cgpaRes && cgpaRes.success) {
                localStorage.setItem("gradewise_current_cgpa", Number(cgpaRes.current_cgpa || 0).toFixed(2));
            }
        } catch (_) {}
    }

    async function fetchSemesterFromServer(semNum) {
        try {
            const res = await fetch(`${API_BASE}/academic/semester/${semNum}`, { credentials: "include" });
            if (!res.ok) return null;
            const json = await res.json();
            return json.success ? json.data : null;
        } catch (_) {
            return null;
        }
    }

    async function fetchCgpaFromServer() {
        try {
            const res = await fetch(`${API_BASE}/academic/cgpa`, { credentials: "include" });
            if (!res.ok) return null;
            return await res.json();
        } catch (_) {
            return null;
        }
    }

    async function resetSemesterOnServer(semNum) {
        try {
            const res = await fetch(`${API_BASE}/academic/semester/${semNum}`, {
                method: "DELETE",
                credentials: "include",
                headers: { "X-CSRF-Token": csrfToken },
            });
            return res.ok;
        } catch (_) {
            return false;
        }
    }

    window.GradeWiseAuth = {
        API_BASE,
        ROOT_PREFIX,
        checkSession,
        fetchMe,
        logout,
        getUser: () => currentUser,
        getCsrfToken: () => csrfToken,
        fetchSemesterFromServer,
        fetchCgpaFromServer,
        resetSemesterOnServer,
    };
})();
