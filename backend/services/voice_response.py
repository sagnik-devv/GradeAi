import re
from typing import Dict, Any, Optional


# Whitelisted navigation routes — Gemini or user intent can only map to these exact paths
SAFE_NAVIGATION_ROUTES = {
    "open_dashboard": {"path": "index.html", "label": "GradeWise Dashboard"},
    "open_calculator": {"path": "index.html", "label": "CGPA Calculator"},
    "open_sem1": {"path": "sem1.html", "label": "Semester 1 Calculator"},
    "open_sem2": {"path": "sem2.html", "label": "Semester 2 Calculator"},
    "open_sem3": {"path": "sem3.html", "label": "Semester 3 Calculator"},
    "open_sem4": {"path": "sem4.html", "label": "Semester 4 Calculator"},
    "open_timetable": {"path": "timetable.html", "label": "Smart Study Timetable"},
    "open_gradebudy": {"path": "copilot.html", "label": "Gradebudy"},
    "open_career": {"path": "career/career.html", "label": "Career & Placement Hub"},
    "open_eligibility": {"path": "career/eligibility.html", "label": "Placement Eligibility Checker"},
    "open_applications": {"path": "career/applications.html", "label": "Applications Tracker"},
    "open_jobs": {"path": "career/jobs.html", "label": "Job & Internship Finder"},
    "open_resume": {"path": "career/resume.html", "label": "AI Resume Builder"},
}

# Predefined state-modifying actions that always require explicit user confirmation
CONFIRMABLE_ACTIONS = {
    "create_study_schedule": {
        "label": "Generate / Update Weekly Study Schedule",
        "description": "This will regenerate your Smart Weekly Study Timetable while enforcing the 3h weekday / 6h weekend limits.",
    },
    "rebalance_timetable": {
        "label": "Auto-Rebalance Missed Study Sessions",
        "description": "This will move incomplete study sessions into available weekend buffer slots.",
    },
    "generate_academic_report": {
        "label": "Open Gradebudy & Generate Academic Report",
        "description": "This will open Gradebudy and trigger your downloadable PDF Academic Report.",
    },
}


class VoiceResponseFormatter:
    """
    Formats AI replies into concise spoken text for TTS and rich markdown for the visual UI,
    and resolves safe, predefined navigation or confirmation-gated actions.
    """

    @staticmethod
    def to_spoken_text(markdown_text: str, max_chars: int = 420) -> str:
        if not markdown_text:
            return ""
        text = markdown_text
        # Strip fenced code blocks from spoken output
        text = re.sub(r"```[\s\S]*?```", " Code example shown on screen. ", text)
        # Strip markdown links [label](url) -> label
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        # Strip headings, bold/italic markers, inline code backticks, blockquotes
        text = re.sub(r"[#*`_~>]+", "", text)
        # Replace bullet markers with natural pauses
        text = re.sub(r"(?m)^\s*[-•]\s+", ". ", text)
        # Collapse whitespace
        text = re.sub(r"\s+", " ", text).strip()
        # Trim nicely at sentence boundary if long
        if len(text) > max_chars:
            cut = text[:max_chars]
            last_dot = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
            if last_dot > 120:
                text = cut[: last_dot + 1]
            else:
                text = cut.rstrip() + "..."
        return text

    @staticmethod
    def detect_predefined_action(user_message: str) -> Optional[Dict[str, Any]]:
        """
        Matches explicit user command intents against whitelisted navigation or
        confirmation-required actions. Never executes arbitrary code or SQL.
        """
        msg = (user_message or "").lower().strip()
        if not msg:
            return None

        # 1. Explicit navigation commands
        nav_verbs = ("open", "go to", "take me to", "show me", "show my", "navigate", "launch", "visit")
        is_nav_request = any(v in msg for v in nav_verbs)

        if is_nav_request:
            if "semester 1" in msg or "sem 1" in msg or "1st sem" in msg:
                return {"type": "navigate", "action_id": "open_sem1", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_sem1"]}
            if "semester 2" in msg or "sem 2" in msg or "2nd sem" in msg:
                return {"type": "navigate", "action_id": "open_sem2", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_sem2"]}
            if "semester 3" in msg or "sem 3" in msg or "3rd sem" in msg:
                return {"type": "navigate", "action_id": "open_sem3", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_sem3"]}
            if "semester 4" in msg or "sem 4" in msg or "4th sem" in msg:
                return {"type": "navigate", "action_id": "open_sem4", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_sem4"]}
            if "cgpa" in msg or "calculator" in msg:
                return {"type": "navigate", "action_id": "open_calculator", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_calculator"]}
            if "timetable" in msg or ("study" in msg and "planner" in msg):
                return {"type": "navigate", "action_id": "open_timetable", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_timetable"]}
            if "eligibility" in msg:
                return {"type": "navigate", "action_id": "open_eligibility", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_eligibility"]}
            if "application" in msg:
                return {"type": "navigate", "action_id": "open_applications", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_applications"]}
            if "job" in msg or "internship" in msg:
                return {"type": "navigate", "action_id": "open_jobs", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_jobs"]}
            if "resume" in msg:
                return {"type": "navigate", "action_id": "open_resume", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_resume"]}
            if "career" in msg or "placement" in msg:
                return {"type": "navigate", "action_id": "open_career", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_career"]}
            if "gradebudy" in msg or "copilot" in msg:
                return {"type": "navigate", "action_id": "open_gradebudy", "requires_confirmation": False, **SAFE_NAVIGATION_ROUTES["open_gradebudy"]}

        # 2. Confirmation-required state-modifying commands
        if ("generate" in msg or "download" in msg or "create" in msg) and "academic report" in msg:
            return {
                "type": "confirmable",
                "action_id": "generate_academic_report",
                "requires_confirmation": True,
                **CONFIRMABLE_ACTIONS["generate_academic_report"],
            }

        if any(w in msg for w in ("create", "generate", "make", "build")) and any(w in msg for w in ("study schedule", "study plan", "timetable")):
            return {
                "type": "confirmable",
                "action_id": "create_study_schedule",
                "requires_confirmation": True,
                **CONFIRMABLE_ACTIONS["create_study_schedule"],
            }

        if "rebalance" in msg and ("timetable" in msg or "schedule" in msg or "missed" in msg):
            return {
                "type": "confirmable",
                "action_id": "rebalance_timetable",
                "requires_confirmation": True,
                **CONFIRMABLE_ACTIONS["rebalance_timetable"],
            }

        return None


voice_response_formatter = VoiceResponseFormatter()
