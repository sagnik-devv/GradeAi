/**
 * GradeWise Voice — Context-Aware AI Voice Assistant
 * Tagline: Your academic life, one conversation away.
 */
(function () {
    "use strict";

    if (window.__gradewiseVoiceInitialized) return;
    window.__gradewiseVoiceInitialized = true;

    const isCareerSubdir = window.location.pathname.includes("/career/");
    const ROOT_PREFIX = isCareerSubdir ? "../" : "";
    const API_BASE = window.location.protocol.startsWith("http")
        ? `${window.location.origin}/api`
        : "http://127.0.0.1:5001/api";

    const SpeechRecognitionAPI = window.SpeechRecognition || window.webkitSpeechRecognition || null;
    const HAS_SPEECH_SYNTH = "speechSynthesis" in window;

    const state = {
        isOpen: false,
        isMinimized: false,
        uiState: "idle", // idle | listening | processing | thinking | speaking | error | permission-denied
        viewMode: "idle", // idle | searching | found | response
        isMuted: sessionStorage.getItem("gw_voice_muted") === "1",
        micPermission: "unknown",
        isStartingMic: false,
        recognition: null,
        mediaRecorder: null,
        mediaStream: null,
        audioChunks: [],
        audioContext: null,
        analyser: null,
        waveRafId: null,
        orbRafId: null,
        orbPhase: 0,
        audioLevel: 0,
        sessionHistory: [],
        abortController: null,
        selectedVoice: null,
        speechQueueId: 0,
    };

    let els = {};

    document.addEventListener("DOMContentLoaded", () => {
        mountVoiceWidget();
        setupGradebudyInlineMic();
        checkMicPermissionStatus();
        initHumanVoiceSelection();
        refreshGreetingName();
        window.addEventListener("beforeunload", cleanupAudioAndSpeech);
    });

    function refreshGreetingName() {
        setTimeout(() => {
            if (window.GradeWiseAuth && typeof window.GradeWiseAuth.getUser === "function") {
                const u = window.GradeWiseAuth.getUser();
                if (u && (u.full_name || u.name) && els.greetingName) {
                    const first = String(u.full_name || u.name).trim().split(/\s+/)[0];
                    els.greetingName.textContent = `Hello ${first}`;
                }
            }
        }, 700);
    }

    function mountVoiceWidget() {
        const hasGradebudyTrigger = Boolean(document.getElementById("chatbot-floating-trigger"));

        const root = document.createElement("div");
        root.className = `gw-voice-root ${hasGradebudyTrigger ? "gw-has-gradebudy" : ""}`;
        root.id = "gw-voice-root";

        root.innerHTML = `
            <button type="button" class="gw-voice-trigger" id="gw-voice-trigger" aria-label="Talk to GradeWise" title="Talk to GradeWise">
                <span class="gw-voice-trigger-pulse" aria-hidden="true"></span>
                <i class="fas fa-microphone"></i>
                <span class="gw-voice-tooltip">Talk to GradeWise</span>
            </button>

            <section class="gw-voice-panel gw-hidden" id="gw-voice-panel" data-view="idle" role="dialog" aria-label="GradeWise Voice Assistant" aria-modal="false">
                <header class="gw-voice-header">
                    <div class="gw-voice-brand">
                        <h4>GradeWise Voice</h4>
                        <span class="gw-mic-perm-pill" id="gw-mic-perm-pill">
                            <i class="fas fa-microphone"></i> Ready
                        </span>
                    </div>
                    <div class="gw-voice-header-actions">
                        <button type="button" class="gw-icon-btn ${state.isMuted ? "gw-active" : ""}" id="gw-mute-btn" title="Mute / Unmute Voice Output" aria-label="Mute or unmute voice output">
                            <i class="fas ${state.isMuted ? "fa-volume-xmark" : "fa-volume-high"}"></i>
                        </button>
                        <button type="button" class="gw-icon-btn" id="gw-min-btn" title="Minimize" aria-label="Minimize voice panel">
                            <i class="fas fa-minus"></i>
                        </button>
                        <button type="button" class="gw-icon-btn" id="gw-close-btn" title="Close" aria-label="Close voice panel">
                            <i class="fas fa-xmark"></i>
                        </button>
                    </div>
                </header>

                <div class="gw-voice-viewport">
                    <!-- Central Luminous Plasma Orb -->
                    <div class="gw-orb-stage">
                        <div class="gw-orb-wrap">
                            <span class="gw-orb-aura" aria-hidden="true"></span>
                            <button type="button" class="gw-orb" id="gw-orb-btn" data-state="idle" aria-label="Activate microphone">
                                <canvas class="gw-orb-canvas" id="gw-orb-canvas" width="288" height="288" aria-hidden="true"></canvas>
                            </button>
                        </div>
                    </div>

                    <!-- Idle Greeting -->
                    <div class="gw-greeting-block" id="gw-greeting-block">
                        <p class="gw-greeting-name" id="gw-greeting-name">Hello Student</p>
                        <h3 class="gw-greeting-headline">How can I <span>help</span><br>you today?</h3>
                    </div>

                    <!-- Transition Banner -->
                    <div class="gw-found-banner" id="gw-found-banner">
                        Great! Here is what I found
                    </div>

                    <!-- Frosted Response Sheet Overlay -->
                    <div class="gw-response-sheet" id="gw-response-sheet">
                        <div class="gw-sheet-topbar">
                            <button type="button" class="gw-sheet-btn" id="gw-back-orb-btn">
                                <i class="fas fa-circle-dot" style="color:#58cc02;"></i> Orb View
                            </button>
                            <button type="button" class="gw-sheet-btn gw-stop-btn" id="gw-stop-speak-btn" disabled>
                                <i class="fas fa-stop"></i> Stop Speaking
                            </button>
                        </div>
                        <div class="gw-history-list" id="gw-history-list" aria-live="polite"></div>
                    </div>

                    <!-- Searching / Thinking Frosted Pill -->
                    <div class="gw-searching-pill" id="gw-searching-pill">
                        <span class="gw-pill-dots" aria-hidden="true"><span></span><span></span></span>
                        <span id="gw-searching-text">Thinking...</span>
                    </div>

                    <!-- Bottom Frosted "Ask anything..." Pill -->
                    <form class="gw-ask-pill" id="gw-text-form">
                        <input type="text" class="gw-ask-input" id="gw-text-input" placeholder="Ask anything..." autocomplete="off" aria-label="Ask GradeWise Voice">
                        <button type="button" class="gw-pill-mic-btn" id="gw-listen-btn" title="Tap to speak" aria-label="Activate microphone">
                            <i class="fas fa-wave-square"></i>
                        </button>
                    </form>
                </div>
            </section>
        `;

        document.body.appendChild(root);

        els = {
            root,
            trigger: document.getElementById("gw-voice-trigger"),
            panel: document.getElementById("gw-voice-panel"),
            muteBtn: document.getElementById("gw-mute-btn"),
            minBtn: document.getElementById("gw-min-btn"),
            closeBtn: document.getElementById("gw-close-btn"),
            permPill: document.getElementById("gw-mic-perm-pill"),
            orbBtn: document.getElementById("gw-orb-btn"),
            orbCanvas: document.getElementById("gw-orb-canvas"),
            greetingName: document.getElementById("gw-greeting-name"),
            searchingText: document.getElementById("gw-searching-text"),
            backOrbBtn: document.getElementById("gw-back-orb-btn"),
            stopSpeakBtn: document.getElementById("gw-stop-speak-btn"),
            historyList: document.getElementById("gw-history-list"),
            textForm: document.getElementById("gw-text-form"),
            textInput: document.getElementById("gw-text-input"),
            listenBtn: document.getElementById("gw-listen-btn"),
        };

        els.trigger.addEventListener("click", () => togglePanel());
        els.closeBtn.addEventListener("click", () => closePanel());
        els.minBtn.addEventListener("click", () => toggleMinimize());
        els.muteBtn.addEventListener("click", () => toggleMute());
        els.orbBtn.addEventListener("click", () => handleMicToggle());
        els.listenBtn.addEventListener("click", () => handleMicToggle());
        els.stopSpeakBtn.addEventListener("click", () => interruptSpeech());
        els.backOrbBtn.addEventListener("click", () => {
            setViewMode("idle");
            setUIState("idle");
        });

        els.textForm.addEventListener("submit", (e) => {
            e.preventDefault();
            const val = (els.textInput.value || "").trim();
            if (!val) return;
            els.textInput.value = "";
            sendVoiceQuery(val);
        });

        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape" && state.isOpen) {
                closePanel();
            }
        });
    }

    function setViewMode(mode) {
        state.viewMode = mode;
        if (els.panel) {
            els.panel.setAttribute("data-view", mode);
        }
    }

    async function checkMicPermissionStatus() {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            state.micPermission = "unsupported";
            updatePermissionUI();
            return;
        }
        if (navigator.permissions && navigator.permissions.query) {
            try {
                const status = await navigator.permissions.query({ name: "microphone" });
                state.micPermission = status.state;
                updatePermissionUI();
                status.onchange = () => {
                    state.micPermission = status.state;
                    updatePermissionUI();
                };
            } catch (_) {
                state.micPermission = "prompt";
                updatePermissionUI();
            }
        }
    }

    function updatePermissionUI() {
        if (!els.permPill) return;
        const map = {
            granted: '<i class="fas fa-check-circle" style="color:#58cc02;"></i> Mic Allowed',
            denied: '<i class="fas fa-ban" style="color:#f87171;"></i> Mic Denied',
            unsupported: '<i class="fas fa-keyboard" style="color:#fbbf24;"></i> Text Mode',
            prompt: '<i class="fas fa-microphone" style="color:#d8b4fe;"></i> Mic Prompt',
            unknown: '<i class="fas fa-microphone" style="color:#86efac;"></i> Ready',
        };
        els.permPill.innerHTML = map[state.micPermission] || map.unknown;
    }

    function setUIState(nextState, statusLabel) {
        state.uiState = nextState;
        if (!els.orbBtn) return;
        els.orbBtn.setAttribute("data-state", nextState);

        if (nextState === "listening") {
            els.listenBtn.classList.add("gw-recording");
            els.listenBtn.innerHTML = '<i class="fas fa-stop"></i>';
            els.textInput.placeholder = "Listening... speak now";
        } else {
            els.listenBtn.classList.remove("gw-recording");
            els.listenBtn.innerHTML = '<i class="fas fa-wave-square"></i>';
            if (nextState === "idle") {
                els.textInput.placeholder = "Ask anything...";
            }
        }

        if (els.searchingText && statusLabel) {
            els.searchingText.textContent = statusLabel;
        } else if (els.searchingText) {
            if (nextState === "processing") els.searchingText.textContent = "Transcribing...";
            else if (nextState === "thinking") els.searchingText.textContent = "Thinking...";
        }

        els.stopSpeakBtn.disabled = nextState !== "speaking";
    }

    function togglePanel() {
        if (state.isOpen) {
            closePanel();
        } else {
            state.isOpen = true;
            state.isMinimized = false;
            els.panel.classList.remove("gw-hidden", "gw-minimized");
            refreshGreetingName();
            startOrbAnimation();
        }
    }

    function toggleMinimize() {
        state.isMinimized = !state.isMinimized;
        els.panel.classList.toggle("gw-minimized", state.isMinimized);
        if (state.isMinimized) stopOrbAnimation();
        else startOrbAnimation();
    }

    function closePanel() {
        state.isOpen = false;
        els.panel.classList.add("gw-hidden");
        stopOrbAnimation();
        cleanupAudioAndSpeech();
        setUIState("idle");
    }

    function toggleMute() {
        state.isMuted = !state.isMuted;
        sessionStorage.setItem("gw_voice_muted", state.isMuted ? "1" : "0");
        els.muteBtn.classList.toggle("gw-active", state.isMuted);
        els.muteBtn.innerHTML = `<i class="fas ${state.isMuted ? "fa-volume-xmark" : "fa-volume-high"}"></i>`;
        if (state.isMuted) interruptSpeech();
    }

    function initHumanVoiceSelection() {
        if (!HAS_SPEECH_SYNTH) return;
        const pick = () => {
            const voices = window.speechSynthesis.getVoices() || [];
            if (!voices.length) return;
            state.selectedVoice = rankBestHumanVoice(voices);
        };
        pick();
        if (typeof window.speechSynthesis.onvoiceschanged !== "undefined") {
            window.speechSynthesis.onvoiceschanged = pick;
        }
    }

    function rankBestHumanVoice(voices) {
        const blocked = /fred|zarvox|trinoids|albert|bells|bubbles|cellos|deranged|whisper|espeak|junior|ralph|boing|bad news|good news|bahh|hysterical|organ|princess/i;
        const english = voices.filter(v => /^en[-_]/i.test(v.lang) && !blocked.test(v.name));
        const pool = english.length ? english : voices.filter(v => !blocked.test(v.name));
        if (!pool.length) return voices[0] || null;

        const score = (v) => {
            const n = (v.name || "").toLowerCase();
            let s = 0;
            if (/natural|neural|online/.test(n)) s += 100;
            if (/aria|jenny|guy|sonia|libby|natasha|neerja|prabhat/.test(n)) s += 85;
            if (/google us english|google uk english female|google uk english male/.test(n)) s += 80;
            if (/enhanced|premium|siri/.test(n)) s += 75;
            if (/samantha|ava|allison|serena|daniel|rishi|isha|karen|moira|tessa/.test(n)) s += 60;
            if (!v.localService) s += 20; // Cloud-backed voices are markedly less robotic
            if (/en-in|en-us|en-gb/i.test(v.lang)) s += 10;
            return s;
        };

        return [...pool].sort((a, b) => score(b) - score(a))[0];
    }

    function prepareHumanSpeechText(raw) {
        return String(raw || "")
            .replace(/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/gu, "")
            .replace(/[*_`#>~]+/g, "")
            .replace(/\s+/g, " ")
            .trim();
    }

    function interruptSpeech() {
        state.speechQueueId += 1;
        if (HAS_SPEECH_SYNTH) {
            window.speechSynthesis.cancel();
        }
        if (state.uiState === "speaking") {
            setUIState("idle");
        }
    }

    async function handleMicToggle() {
        if (state.uiState === "listening") {
            stopListeningSession();
            return;
        }
        if (state.isStartingMic) return;
        interruptSpeech();
        await startListeningSession();
    }

    async function startListeningSession() {
        if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            state.micPermission = "unsupported";
            updatePermissionUI();
            setUIState("permission-denied");
            els.textInput.placeholder = "Mic unavailable — type here...";
            els.textInput.focus();
            return;
        }

        state.isStartingMic = true;
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            state.mediaStream = stream;
            state.micPermission = "granted";
            updatePermissionUI();
            startAudioMonitor(stream);
            setViewMode("idle");
            setUIState("listening");

            if (SpeechRecognitionAPI) {
                startWebSpeechRecognition();
            } else {
                startMediaRecorderFallback(stream);
            }
        } catch (err) {
            if (err && (err.name === "NotAllowedError" || err.name === "PermissionDeniedError")) {
                state.micPermission = "denied";
                updatePermissionUI();
                setUIState("permission-denied");
                els.textInput.placeholder = "Mic denied — type your question...";
                els.textInput.focus();
            } else {
                setUIState("error");
                els.textInput.placeholder = "Mic error — type your question...";
            }
        } finally {
            state.isStartingMic = false;
        }
    }

    function startWebSpeechRecognition() {
        let finalTranscript = "";
        const rec = new SpeechRecognitionAPI();
        rec.lang = "en-IN";
        rec.interimResults = true;
        rec.continuous = false;
        state.recognition = rec;

        rec.onresult = (event) => {
            let interim = "";
            for (let i = event.resultIndex; i < event.results.length; i++) {
                const t = event.results[i][0].transcript;
                if (event.results[i].isFinal) finalTranscript += t + " ";
                else interim += t;
            }
            els.textInput.value = (finalTranscript + interim).trim();
        };

        rec.onerror = (event) => {
            if (event.error === "not-allowed" || event.error === "service-not-allowed") {
                state.micPermission = "denied";
                updatePermissionUI();
                setUIState("permission-denied");
                cleanupMicStreamOnly();
                return;
            }
            if (state.mediaStream && !state.mediaRecorder) {
                startMediaRecorderFallback(state.mediaStream);
            } else {
                setUIState("error");
                cleanupMicStreamOnly();
            }
        };

        rec.onend = () => {
            state.recognition = null;
            if (state.mediaRecorder) return;
            cleanupMicStreamOnly();
            const cleaned = (finalTranscript || els.textInput.value || "").trim();
            els.textInput.value = "";
            if (cleaned) {
                sendVoiceQuery(cleaned);
            } else if (state.uiState === "listening") {
                setUIState("idle");
                els.textInput.placeholder = "No speech heard — try again...";
            }
        };

        try {
            rec.start();
        } catch (_) {
            if (state.mediaStream) startMediaRecorderFallback(state.mediaStream);
        }
    }

    function startMediaRecorderFallback(stream) {
        if (typeof MediaRecorder === "undefined") {
            setUIState("error");
            cleanupMicStreamOnly();
            return;
        }
        const preferredMime = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "audio/mp4";
        const recorder = new MediaRecorder(stream, { mimeType: preferredMime });
        state.mediaRecorder = recorder;
        state.audioChunks = [];

        recorder.ondataavailable = (e) => {
            if (e.data && e.data.size > 0) state.audioChunks.push(e.data);
        };

        recorder.onstop = async () => {
            state.mediaRecorder = null;
            cleanupMicStreamOnly();
            const blob = new Blob(state.audioChunks, { type: preferredMime });
            state.audioChunks = [];
            if (blob.size < 256) {
                setUIState("idle");
                return;
            }
            await transcribeAudioViaBackend(blob, preferredMime);
        };

        recorder.start();
    }

    function stopListeningSession() {
        if (state.recognition) {
            try { state.recognition.stop(); } catch (_) {}
        }
        if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") {
            setViewMode("searching");
            setUIState("processing", "Transcribing...");
            try { state.mediaRecorder.stop(); } catch (_) {}
        }
    }

    async function parseJsonSafe(res, fallbackMsg) {
        const text = await res.text();
        try {
            return JSON.parse(text);
        } catch (_) {
            throw new Error(res.ok ? fallbackMsg : `${fallbackMsg} (HTTP ${res.status})`);
        }
    }

    async function transcribeAudioViaBackend(blob, mimeType) {
        setViewMode("searching");
        setUIState("processing", "Transcribing...");
        const formData = new FormData();
        formData.append("audio", blob, mimeType.includes("mp4") ? "voice.mp4" : "voice.webm");
        formData.append("mime_type", mimeType);

        try {
            const res = await fetch(`${API_BASE}/voice/transcribe`, { method: "POST", body: formData });
            const data = await parseJsonSafe(res, "Transcription failed.");
            if (!res.ok || !data.success) throw new Error(data.error || "Transcription failed.");
            const transcript = (data.transcript || "").trim();
            if (!transcript) {
                setViewMode("idle");
                setUIState("idle");
                return;
            }
            await sendVoiceQuery(transcript);
        } catch (err) {
            setViewMode("response");
            setUIState("error");
            appendMessage("bot", `⚠️ ${err.message || "Transcription unavailable. Please type your query."}`);
        }
    }

    async function sendVoiceQuery(userText) {
        if (state.abortController) state.abortController.abort();
        state.abortController = new AbortController();

        appendMessage("user", userText);
        setViewMode("searching");
        setUIState("thinking", "Thinking...");

        try {
            const res = await fetch(`${API_BASE}/voice/query`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                signal: state.abortController.signal,
                body: JSON.stringify({
                    message: userText,
                    session_history: state.sessionHistory.slice(-6),
                }),
            });
            const data = await parseJsonSafe(res, "Failed to reach GradeWise Voice.");
            if (!res.ok || !data.success) throw new Error(data.error || "Failed to reach GradeWise Voice.");

            // Brief "Great! Here is what I found" transition matching the reference choreography
            setViewMode("found");
            setTimeout(() => {
                if (state.viewMode === "found") {
                    setViewMode("response");
                }
            }, 420);

            appendMessage("bot", data.display_text, data.action);
            speakText(data.spoken_text || data.display_text);

            if (data.action && data.action.type === "navigate" && !data.action.requires_confirmation && data.action.path) {
                setTimeout(() => {
                    window.location.href = ROOT_PREFIX + data.action.path;
                }, 1100);
            }
        } catch (err) {
            if (err.name === "AbortError") return;
            setViewMode("response");
            setUIState("error");
            appendMessage("bot", `⚠️ ${err.message || "Could not process your request."}`);
        }
    }

    async function confirmPendingAction(actionId, cardEl) {
        if (cardEl) cardEl.querySelectorAll("button").forEach(b => { b.disabled = true; });
        setViewMode("searching");
        setUIState("thinking", "Executing...");
        try {
            const res = await fetch(`${API_BASE}/voice/confirm-action`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ action_id: actionId, confirmed: true }),
            });
            const data = await parseJsonSafe(res, "Could not complete action.");
            if (!res.ok || !data.success) throw new Error(data.error || "Could not complete action.");
            setViewMode("response");
            appendMessage("bot", data.display_text);
            speakText(data.spoken_text || data.display_text);
            if (data.navigate_to) {
                setTimeout(() => {
                    window.location.href = ROOT_PREFIX + data.navigate_to;
                }, 1200);
            }
        } catch (err) {
            setViewMode("response");
            setUIState("error");
            appendMessage("bot", `⚠️ ${err.message}`);
        }
    }

    function speakText(text) {
        const cleanText = prepareHumanSpeechText(text);
        if (state.isMuted || !HAS_SPEECH_SYNTH || !cleanText) {
            setUIState("idle");
            return;
        }
        window.speechSynthesis.cancel();
        const queueId = ++state.speechQueueId;

        if (!state.selectedVoice) {
            initHumanVoiceSelection();
        }

        // Split into natural sentence chunks so prosody sounds conversational instead of monotonous
        const sentences = cleanText.match(/[^.!?]+[.!?]*/g) || [cleanText];
        const chunks = sentences.map(s => s.trim()).filter(Boolean);
        let idx = 0;

        const speakNext = () => {
            if (queueId !== state.speechQueueId || idx >= chunks.length) {
                if (queueId === state.speechQueueId) setUIState("idle");
                return;
            }
            const utterance = new SpeechSynthesisUtterance(chunks[idx++]);
            if (state.selectedVoice) {
                utterance.voice = state.selectedVoice;
                utterance.lang = state.selectedVoice.lang;
            }
            utterance.rate = 0.96;
            utterance.pitch = 1.02;
            utterance.volume = 1.0;

            utterance.onstart = () => {
                if (queueId === state.speechQueueId) setUIState("speaking");
            };
            utterance.onend = () => {
                if (queueId !== state.speechQueueId) return;
                if (idx < chunks.length) {
                    setTimeout(speakNext, 90);
                } else {
                    setUIState("idle");
                }
            };
            utterance.onerror = () => {
                if (queueId === state.speechQueueId) setUIState("idle");
            };

            setUIState("speaking");
            window.speechSynthesis.speak(utterance);
        };

        speakNext();
    }

    function appendMessage(role, text, action = null) {
        state.sessionHistory.push({ role: role === "user" ? "user" : "assistant", content: text });
        if (!els.historyList) return;

        const msgDiv = document.createElement("div");
        msgDiv.className = `gw-msg ${role === "user" ? "gw-user" : "gw-bot"}`;
        msgDiv.innerHTML = formatSimpleMarkdown(text);

        if (action && action.requires_confirmation) {
            const card = document.createElement("div");
            card.className = "gw-confirm-card";

            const confirmBtn = document.createElement("button");
            confirmBtn.type = "button";
            confirmBtn.className = "gw-ctrl-btn gw-primary";
            confirmBtn.innerHTML = '<i class="fas fa-check"></i> Confirm Action';
            confirmBtn.addEventListener("click", () => confirmPendingAction(action.action_id, card));

            const cancelBtn = document.createElement("button");
            cancelBtn.type = "button";
            cancelBtn.className = "gw-ctrl-btn";
            cancelBtn.textContent = "Cancel";
            cancelBtn.addEventListener("click", () => {
                card.remove();
                appendMessage("bot", "Action cancelled. No changes were made.");
            });

            card.appendChild(confirmBtn);
            card.appendChild(cancelBtn);
            msgDiv.appendChild(card);
        }

        els.historyList.appendChild(msgDiv);
        els.historyList.scrollTop = els.historyList.scrollHeight;
    }

    function formatSimpleMarkdown(raw) {
        const escaped = String(raw || "")
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;");
        return escaped
            .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>")
            .replace(/\*([^*]+)\*/g, "<em>$1</em>")
            .replace(/\n/g, "<br>");
    }

    function startAudioMonitor(stream) {
        const AudioCtx = window.AudioContext || window.webkitAudioContext;
        if (!AudioCtx) return;
        try {
            const ctx = new AudioCtx();
            const source = ctx.createMediaStreamSource(stream);
            const analyser = ctx.createAnalyser();
            analyser.fftSize = 64;
            source.connect(analyser);
            state.audioContext = ctx;
            state.analyser = analyser;

            const dataArray = new Uint8Array(analyser.frequencyBinCount);
            const sample = () => {
                if (!state.analyser) return;
                state.waveRafId = requestAnimationFrame(sample);
                analyser.getByteFrequencyData(dataArray);
                let sum = 0;
                for (let i = 0; i < dataArray.length; i++) sum += dataArray[i];
                state.audioLevel = Math.min(1, (sum / (dataArray.length * 255)) * 2.5);
            };
            sample();
        } catch (_) {}
    }

    function startOrbAnimation() {
        if (state.orbRafId || !els.orbCanvas) return;
        const ctx = els.orbCanvas.getContext("2d");
        const w = els.orbCanvas.width;
        const h = els.orbCanvas.height;
        const cx = w / 2;
        const cy = h / 2;
        const radius = w * 0.43;

        const renderFrame = () => {
            if (!state.isOpen || state.isMinimized) {
                state.orbRafId = null;
                return;
            }
            state.orbRafId = requestAnimationFrame(renderFrame);

            const st = state.uiState;
            const speedMap = {
                idle: 0.017,
                listening: 0.042 + state.audioLevel * 0.045,
                processing: 0.055,
                thinking: 0.052,
                speaking: 0.038,
                error: 0.012,
                "permission-denied": 0.01,
            };
            state.orbPhase += speedMap[st] || 0.017;
            const t = state.orbPhase;

            if (st !== "listening") state.audioLevel *= 0.9;
            const energy = st === "listening"
                ? 0.38 + state.audioLevel * 0.62
                : (st === "speaking" ? 0.45 + 0.25 * Math.sin(t * 2.4) : (st === "thinking" || st === "processing" ? 0.55 : 0.22));

            ctx.clearRect(0, 0, w, h);

            ctx.save();
            ctx.beginPath();
            ctx.arc(cx, cy, radius, 0, Math.PI * 2);
            ctx.clip();

            // Deep obsidian core
            const bgGrad = ctx.createRadialGradient(cx, cy * 0.82, radius * 0.12, cx, cy, radius);
            bgGrad.addColorStop(0, "#12182b");
            bgGrad.addColorStop(0.62, "#070b17");
            bgGrad.addColorStop(1, "#03050b");
            ctx.fillStyle = bgGrad;
            ctx.fillRect(0, 0, w, h);

            // Flowing luminous silk-ribbons with white-hot specular arcs (GradeWise Green & Purple)
            ctx.globalCompositeOperation = "lighter";
            const ribbons = (st === "error" || st === "permission-denied")
                ? [
                    { c1: "rgba(239,68,68,0.62)", c2: "rgba(255,255,255,0.68)", w: 2.8 },
                    { c1: "rgba(245,158,11,0.5)", c2: "rgba(254,202,202,0.55)", w: 2.0 },
                    { c1: "rgba(185,28,28,0.45)", c2: "rgba(252,165,165,0.45)", w: 3.4 },
                ]
                : [
                    { c1: "rgba(88, 204, 2, 0.68)", c2: "rgba(255, 255, 255, 0.78)", w: 2.6 },
                    { c1: "rgba(168, 85, 247, 0.72)", c2: "rgba(233, 213, 255, 0.72)", w: 2.2 },
                    { c1: "rgba(16, 185, 129, 0.56)", c2: "rgba(187, 247, 208, 0.68)", w: 3.2 },
                    { c1: "rgba(126, 34, 206, 0.54)", c2: "rgba(88, 204, 2, 0.54)", w: 1.9 },
                ];

            for (let r = 0; r < ribbons.length; r++) {
                ctx.beginPath();
                const steps = 48;
                const baseR = radius * (0.68 + 0.1 * Math.sin(t * 0.8 + r));
                const rot = t * (r % 2 === 0 ? 0.75 : -0.62) + r * 1.4;

                for (let i = 0; i <= steps; i++) {
                    const angle = (i / steps) * Math.PI * 2;
                    const wave1 = Math.sin(angle * 2 + rot) * (12 + energy * 18);
                    const wave2 = Math.cos(angle * 3 - rot * 1.25) * (7 + energy * 11);
                    const rr = baseR + wave1 + wave2;
                    const x = cx + Math.cos(angle) * rr * (0.94 + 0.1 * Math.sin(rot + r));
                    const y = cy + Math.sin(angle) * rr * (0.85 + 0.15 * Math.cos(rot - r));
                    if (i === 0) ctx.moveTo(x, y);
                    else ctx.lineTo(x, y);
                }
                ctx.closePath();

                const grad = ctx.createLinearGradient(
                    cx + Math.cos(rot) * radius,
                    cy + Math.sin(rot) * radius,
                    cx - Math.cos(rot) * radius,
                    cy - Math.sin(rot) * radius
                );
                grad.addColorStop(0, ribbons[r].c2);
                grad.addColorStop(0.45, ribbons[r].c1);
                grad.addColorStop(1, "rgba(255, 255, 255, 0.12)");

                ctx.strokeStyle = grad;
                ctx.lineWidth = ribbons[r].w + energy * 1.4;
                ctx.shadowColor = ribbons[r].c1;
                ctx.shadowBlur = 16;
                ctx.stroke();

                ctx.fillStyle = ribbons[r].c1.replace(/0\.\d+\)/, "0.07)");
                ctx.fill();
            }

            // Crisp outer glass rim arc
            ctx.globalCompositeOperation = "source-over";
            ctx.shadowBlur = 0;
            const rimGrad = ctx.createLinearGradient(cx - radius, cy - radius, cx + radius, cy + radius);
            rimGrad.addColorStop(0, "rgba(255, 255, 255, 0.5)");
            rimGrad.addColorStop(0.4, "rgba(168, 85, 247, 0.25)");
            rimGrad.addColorStop(0.7, "rgba(88, 204, 2, 0.35)");
            rimGrad.addColorStop(1, "rgba(255, 255, 255, 0.42)");
            ctx.strokeStyle = rimGrad;
            ctx.lineWidth = 2.6;
            ctx.beginPath();
            ctx.arc(cx, cy, radius - 1.5, 0, Math.PI * 2);
            ctx.stroke();

            ctx.restore();
        };

        renderFrame();
    }

    function stopOrbAnimation() {
        if (state.orbRafId) {
            cancelAnimationFrame(state.orbRafId);
            state.orbRafId = null;
        }
    }

    function cleanupMicStreamOnly() {
        if (state.waveRafId) {
            cancelAnimationFrame(state.waveRafId);
            state.waveRafId = null;
        }
        if (state.audioContext) {
            try { state.audioContext.close(); } catch (_) {}
            state.audioContext = null;
            state.analyser = null;
        }
        if (state.mediaStream) {
            state.mediaStream.getTracks().forEach(t => t.stop());
            state.mediaStream = null;
        }
        state.audioLevel = 0;
    }

    function cleanupAudioAndSpeech() {
        if (state.recognition) {
            try { state.recognition.abort(); } catch (_) {}
            state.recognition = null;
        }
        if (state.mediaRecorder && state.mediaRecorder.state !== "inactive") {
            try { state.mediaRecorder.stop(); } catch (_) {}
            state.mediaRecorder = null;
        }
        cleanupMicStreamOnly();
        interruptSpeech();
        if (state.abortController) {
            state.abortController.abort();
            state.abortController = null;
        }
    }

    /**
     * Integrates a microphone button beside #chat-user-input inside Gradebudy (copilot.html & timetable.html)
     */
    function setupGradebudyInlineMic() {
        const inputBar = document.querySelector(".chatbot-input-bar");
        const chatInput = document.getElementById("chat-user-input");
        const sendBtn = document.getElementById("chat-send-btn");
        if (!inputBar || !chatInput || !sendBtn || document.getElementById("gradebudy-mic-btn")) return;

        const micBtn = document.createElement("button");
        micBtn.type = "button";
        micBtn.id = "gradebudy-mic-btn";
        micBtn.className = "gradebudy-mic-btn";
        micBtn.title = "Speak to Gradebudy";
        micBtn.setAttribute("aria-label", "Speak to Gradebudy");
        micBtn.innerHTML = '<i class="fas fa-microphone"></i>';
        inputBar.insertBefore(micBtn, sendBtn);

        let inlineRec = null;
        let inlineRecorder = null;
        let inlineStream = null;
        let isRecordingInline = false;

        const stopInline = () => {
            isRecordingInline = false;
            micBtn.classList.remove("recording");
            micBtn.innerHTML = '<i class="fas fa-microphone"></i>';
            if (inlineRec) {
                try { inlineRec.stop(); } catch (_) {}
                inlineRec = null;
            }
            if (inlineRecorder && inlineRecorder.state !== "inactive") {
                try { inlineRecorder.stop(); } catch (_) {}
            }
            if (inlineStream) {
                inlineStream.getTracks().forEach(t => t.stop());
                inlineStream = null;
            }
        };

        micBtn.addEventListener("click", async () => {
            if (isRecordingInline) {
                stopInline();
                return;
            }
            if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
                chatInput.placeholder = "Voice unsupported here — type your question...";
                chatInput.focus();
                return;
            }

            try {
                inlineStream = await navigator.mediaDevices.getUserMedia({ audio: true });
                isRecordingInline = true;
                micBtn.classList.add("recording");
                micBtn.innerHTML = '<i class="fas fa-stop"></i>';

                if (SpeechRecognitionAPI) {
                    let finalText = "";
                    inlineRec = new SpeechRecognitionAPI();
                    inlineRec.lang = "en-IN";
                    inlineRec.interimResults = true;
                    inlineRec.onresult = (ev) => {
                        let interim = "";
                        for (let i = ev.resultIndex; i < ev.results.length; i++) {
                            if (ev.results[i].isFinal) finalText += ev.results[i][0].transcript + " ";
                            else interim += ev.results[i][0].transcript;
                        }
                        chatInput.value = (finalText + interim).trim();
                    };
                    inlineRec.onerror = () => stopInline();
                    inlineRec.onend = () => {
                        const text = chatInput.value.trim();
                        stopInline();
                        if (text) sendBtn.click();
                    };
                    inlineRec.start();
                } else {
                    const mime = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "audio/mp4";
                    const chunks = [];
                    inlineRecorder = new MediaRecorder(inlineStream, { mimeType: mime });
                    inlineRecorder.ondataavailable = (e) => { if (e.data.size > 0) chunks.push(e.data); };
                    inlineRecorder.onstop = async () => {
                        const blob = new Blob(chunks, { type: mime });
                        stopInline();
                        const fd = new FormData();
                        fd.append("audio", blob, "gradebudy.webm");
                        fd.append("mime_type", mime);
                        try {
                            const res = await fetch(`${API_BASE}/voice/transcribe`, { method: "POST", body: fd });
                            const json = await res.json();
                            if (json.success && json.transcript) {
                                chatInput.value = json.transcript;
                                sendBtn.click();
                            }
                        } catch (_) {}
                    };
                    inlineRecorder.start();
                }
            } catch (_) {
                stopInline();
                chatInput.placeholder = "Mic permission denied — type your question...";
                chatInput.focus();
            }
        });
    }
})();
