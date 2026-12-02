import re
import time
import logging
from collections import defaultdict, deque
from typing import Dict, Any, List, Optional

from backend.config import Config
from backend.database.db import db
from backend.models.academic import SemesterRecord, SubjectRecord
from backend.models.chat import ChatMessage
from backend.models.jobs import Job
from backend.models.resume import Resume
from backend.ml.predict_sgpa import predictor
from backend.services.academic_service import academic_service
from backend.services.scheduling_service import scheduling_service
from backend.services.eligibility_service import eligibility_service
from backend.services.gemini_service import gemini_service
from backend.services.voice_response import voice_response_formatter

logger = logging.getLogger("GradeWise.VoiceService")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


class VoiceService:
    """
    Core intelligence orchestrator for GradeWise Voice:
    - Enforces per-student rate limiting & input validation
    - Resolves safe, predefined navigation / confirmation-gated actions
    - Performs deterministic CGPA/SGPA math & projections from verified DB records
    - Retrieves ONLY relevant domain context for the query (academic, timetable, career, or general)
    - Shares persistent ChatMessage history with Gradebudy
    """

    def __init__(self):
        self._rate_buckets: Dict[int, deque] = defaultdict(deque)

    def check_rate_limit(self, student_id: int) -> bool:
        now = time.time()
        window = 60.0
        limit = Config.VOICE_RATE_LIMIT_PER_MIN
        bucket = self._rate_buckets[student_id]
        while bucket and now - bucket[0] > window:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True

    @staticmethod
    def classify_domains(user_message: str, recent_history: List[Dict[str, str]]) -> List[str]:
        msg = (user_message or "").lower()
        recent_text = " ".join(m.get("content", "").lower() for m in (recent_history or [])[-4:])
        combined = f"{msg} {recent_text}"

        domains = set()
        if any(k in msg for k in ("cgpa", "sgpa", "gpa", "grade", "marks", "subject", "semester", "backlog", "predict", "forecast", "credit", "reach", "what if")):
            domains.add("academic")
        if any(k in msg for k in ("study", "timetable", "schedule", "today", "tomorrow", "week", "hours", "backlog", "cert", "priorit", "rebalance")):
            domains.add("timetable")
        if any(k in msg for k in ("eligib", "company", "google", "amazon", "microsoft", "deloitte", "resume", "ats", "job", "intern", "career", "placement", "skill")):
            domains.add("career")

        # Follow-up continuity: if the user asks a short follow-up like "what if I get a 9 next semester?"
        if not domains:
            if any(k in combined for k in ("cgpa", "sgpa", "semester")):
                domains.add("academic")
            elif any(k in combined for k in ("timetable", "study", "schedule")):
                domains.add("timetable")
            elif any(k in combined for k in ("eligib", "resume", "job", "company")):
                domains.add("career")
            else:
                domains.add("general")

        return sorted(domains)

    @staticmethod
    def compute_academic_metrics(student, semesters: List[SemesterRecord], all_subjects: List[SubjectRecord], user_message: str) -> Dict[str, Any]:
        """
        Deterministic academic math from actual SemesterRecord & SubjectRecord rows.
        Never approximates or invents numbers.
        """
        completed_sems = [s for s in semesters if (s.sgpa or 0) > 0 and (s.total_credits or 0) > 0]
        total_credits = sum(float(s.total_credits or 0) for s in completed_sems)
        total_weighted = sum(float(s.sgpa or 0) * float(s.total_credits or 0) for s in completed_sems)
        computed_cgpa = round(total_weighted / total_credits, 2) if total_credits > 0 else 0.0

        # Find highest/lowest impact subjects (strictly from graded/entered subjects)
        weakest_subject = None
        strongest_subject = None
        if all_subjects:
            scored = [
                s for s in all_subjects
                if s.max_marks and s.max_marks > 0 and (s.total_marks or 0) > 0 and s.grade not in ("--", None, "")
            ]
            if scored:
                weakest_subject = min(scored, key=lambda s: (s.total_marks / s.max_marks))
                strongest_subject = max(scored, key=lambda s: (s.total_marks / s.max_marks))

        # Projection math: "What if I get a 9 next semester?" or "How much do I need to reach 8.5?"
        msg = (user_message or "").lower()
        avg_sem_credits = round(total_credits / len(semesters), 1) if semesters else 22.0
        projection_note = None

        what_if_match = re.search(r"(?:get|score|have|achieve)\s+(?:a\s+)?(\d+(?:\.\d+)?)\s*(?:sgpa)?\s*(?:next|in\s+next)?", msg)
        if what_if_match and ("next" in msg or "if i" in msg or "what if" in msg):
            hyp_sgpa = float(what_if_match.group(1))
            if 0.0 <= hyp_sgpa <= 10.0:
                new_total_credits = total_credits + avg_sem_credits
                projected_cgpa = round((total_weighted + hyp_sgpa * avg_sem_credits) / new_total_credits, 2) if new_total_credits > 0 else round(hyp_sgpa, 2)
                projection_note = (
                    f"Exact Projection (assuming ~{avg_sem_credits:.0f} credits next semester): "
                    f"Scoring {hyp_sgpa:.2f} SGPA next semester would bring your CGPA from {computed_cgpa:.2f} to {projected_cgpa:.2f}."
                )

        target_match = re.search(r"(?:reach|target|get\s+to|hit)\s+(?:an?\s+)?(\d+(?:\.\d+)?)\s*(?:cgpa)?", msg)
        if target_match and ("need" in msg or "reach" in msg or "target" in msg):
            target_val = float(target_match.group(1))
            if 0.0 <= target_val <= 10.0:
                needed_sgpa = round(((target_val * (total_credits + avg_sem_credits)) - total_weighted) / avg_sem_credits, 2)
                if needed_sgpa > 10.0:
                    max_possible = round((total_weighted + 10.0 * avg_sem_credits) / (total_credits + avg_sem_credits), 2)
                    projection_note = (
                        f"Exact Target Calculation (assuming ~{avg_sem_credits:.0f} credits next semester): "
                        f"Reaching {target_val:.2f} CGPA in one semester would require {needed_sgpa:.2f} SGPA (above the 10.00 scale). "
                        f"Even with a 10.00 SGPA next semester, your maximum attainable CGPA is {max_possible:.2f}."
                    )
                elif needed_sgpa <= 0.0:
                    projection_note = f"You have already exceeded {target_val:.2f} CGPA (current CGPA: {computed_cgpa:.2f})."
                else:
                    projection_note = (
                        f"Exact Target Calculation (assuming ~{avg_sem_credits:.0f} credits next semester): "
                        f"You need an SGPA of {needed_sgpa:.2f} next semester to reach a {target_val:.2f} CGPA."
                    )

        return {
            "computed_cgpa": computed_cgpa,
            "total_credits": round(total_credits, 1),
            "semesters_count": len(completed_sems),
            "weakest_subject": weakest_subject,
            "strongest_subject": strongest_subject,
            "projection_note": projection_note,
        }

    def build_targeted_context(self, student, domains: List[str], user_message: str) -> Dict[str, Any]:
        """
        Fetches only the relevant database slices requested by `domains`.
        """
        context_parts: List[str] = [
            f"Student: {student.name} | Program: {student.program} | Current Semester: {student.current_semester} | Target Role: {student.career_role or 'Full Stack Software Engineer'}"
        ]
        academic_metrics = None

        if "academic" in domains or "general" in domains:
            semesters = SemesterRecord.query.filter_by(student_id=student.id).order_by(SemesterRecord.semester_number).all()
            all_subjects = SubjectRecord.query.filter_by(student_id=student.id).all()
            academic_metrics = self.compute_academic_metrics(student, semesters, all_subjects, user_message)

            context_parts.append(
                f"=== ACADEMIC PERFORMANCE ===\n"
                f"Verified CGPA: {academic_metrics['computed_cgpa']:.2f} across {academic_metrics['semesters_count']} recorded semester(s) ({academic_metrics['total_credits']} credits).\n"
                f"Target CGPA: {student.target_cgpa:.2f}"
            )
            if semesters:
                sem_blocks = []
                for s in semesters:
                    subs = [
                        sub for sub in s.subjects.all()
                        if (sub.total_marks or 0) > 0 or (sub.grade and sub.grade != "--")
                    ]
                    sub_lines = [
                        f"  * {sub.code} ({sub.name}): {sub.total_marks:.1f}/{sub.max_marks:.0f}, Grade {sub.grade} ({sub.grade_points:.1f} pts), {sub.credits:.1f} cr"
                        for sub in subs
                    ]
                    header = f"- Sem {s.semester_number}: SGPA {s.sgpa:.2f} ({s.total_credits:.1f} credits)"
                    if sub_lines:
                        sem_blocks.append(header + "\n" + "\n".join(sub_lines))
                    else:
                        sem_blocks.append(header)
                context_parts.append("Semester-wise SGPA & Subject Grades (from Sem 1-4 Calculators):\n" + "\n".join(sem_blocks))
            else:
                context_parts.append("No completed semester marksheets recorded yet.")

            if academic_metrics["weakest_subject"]:
                ws = academic_metrics["weakest_subject"]
                pct = round((ws.total_marks / ws.max_marks) * 100, 1) if ws.max_marks else 0
                context_parts.append(f"Lowest-scoring subject: {ws.code} ({ws.name}) at {ws.total_marks:.1f}/{ws.max_marks:.0f} ({pct}%, Grade: {ws.grade or 'N/A'})")

            if academic_metrics["projection_note"]:
                context_parts.append(academic_metrics["projection_note"])

            pred_res = predictor.predict(student, semesters)
            if pred_res.get("has_prediction"):
                context_parts.append(f"ML Forecast Next SGPA: {pred_res['predicted_sgpa']} ({pred_res['confidence']})")

        if "timetable" in domains:
            weekly = scheduling_service.get_weekly_calendar_and_tasks(student.id)
            summary = weekly.get("summary", {})
            tasks = weekly.get("tasks", [])
            backlogs = scheduling_service.get_unresolved_backlogs(student)
            backlog_hours = round(sum(float(t.get("duration_hours", 0)) for t in tasks if t.get("is_backlog")), 1)
            today_tasks = [t for t in tasks if t.get("is_today")]
            today_str = ", ".join(f"{t['title']} ({t['duration_hours']}h, {t['status']})" for t in today_tasks) or "No sessions scheduled today."
            context_parts.append(
                f"=== SMART STUDY TIMETABLE ===\n"
                f"Weekly Load: {summary.get('total_weekly_hours', 0)}h | Weekday Cap (3.0h/day) Compliant: {summary.get('weekday_compliance', True)} | Weekend Cap (6.0h/day) Compliant: {summary.get('weekend_compliance', True)}\n"
                f"Unresolved Backlogs: {len(backlogs)} | Weekly Backlog Study Hours: {backlog_hours}h\n"
                f"Today's Sessions: {today_str}"
            )

        if "career" in domains:
            elig_res = eligibility_service.check_all_eligibility(student.id)
            companies = elig_res.get("results", []) if isinstance(elig_res, dict) else []
            eligible_names = [c.get("name") for c in companies if c.get("overall_status") in ("Eligible", "Conditionally Eligible")][:6]
            ineligible_names = [f"{c.get('name')} ({c.get('overall_status', 'Not Eligible')})" for c in companies if c.get("overall_status") == "Not Eligible"][:4]

            resume = Resume.query.filter_by(student_id=student.id).first()
            resume_line = f"Latest Resume Title: {resume.title}" if resume else "No resume saved yet."

            jobs = Job.query.order_by(Job.id.desc()).limit(5).all()
            jobs_line = ", ".join(f"{j.title} @ {j.company_name}" for j in jobs) if jobs else "No live jobs synced yet."

            context_parts.append(
                f"=== CAREER & PLACEMENT ===\n"
                f"Eligible Companies ({len(eligible_names)} shown): {', '.join(eligible_names) or 'None evaluated yet'}\n"
                f"Ineligible Sample: {', '.join(ineligible_names) or 'None'}\n"
                f"{resume_line}\n"
                f"Recent Job Listings: {jobs_line}"
            )

        return {
            "context_text": "\n\n".join(context_parts),
            "academic_metrics": academic_metrics,
        }

    def process_voice_query(self, user_message: str, session_history: Optional[List[Dict[str, str]]] = None, student=None) -> Dict[str, Any]:
        if student is None:
            student = academic_service.get_or_create_default_student()
        cleaned = (user_message or "").strip()

        if not cleaned:
            return {"success": False, "error": "Voice query cannot be empty.", "code": "empty_query", "status_code": 400}
        if len(cleaned) > 1500:
            return {"success": False, "error": "Query exceeds 1500 character limit.", "code": "input_too_long", "status_code": 400}
        if not self.check_rate_limit(student.id):
            return {"success": False, "error": "Rate limit reached. Please wait a few seconds before sending another voice query.", "code": "rate_limited", "status_code": 429}

        # 1. Check predefined safe navigation or confirmation-gated actions
        action = voice_response_formatter.detect_predefined_action(cleaned)
        if action and action.get("type") == "navigate":
            reply_text = f"Opening **{action['label']}** for you now."
            self._persist_turn(student.id, cleaned, reply_text)
            return {
                "success": True,
                "display_text": reply_text,
                "spoken_text": f"Opening {action['label']} for you now.",
                "action": action,
                "model_used": "gradewise-action-router",
            }

        if action and action.get("type") == "confirmable":
            reply_text = (
                f"**Confirmation required:** {action['label']}.\n\n"
                f"{action['description']}\n\n"
                "Please click **Confirm Action** below or say *'Yes, confirm'* to proceed."
            )
            self._persist_turn(student.id, cleaned, reply_text)
            return {
                "success": True,
                "display_text": reply_text,
                "spoken_text": f"Confirmation required for {action['label']}. {action['description']} Click Confirm Action to proceed.",
                "action": action,
                "model_used": "gradewise-action-router",
            }

        # 2. Load recent shared conversation context (Gradebudy + GradeWise Voice)
        recent_msgs = ChatMessage.query.filter_by(student_id=student.id).order_by(ChatMessage.created_at.desc()).limit(6).all()
        recent_msgs.reverse()
        history = [{"role": m.role, "content": m.content} for m in recent_msgs]
        if session_history:
            for item in session_history[-4:]:
                if isinstance(item, dict) and item.get("content"):
                    history.append({"role": item.get("role", "user"), "content": item["content"]})

        # 3. Targeted database context retrieval
        domains = self.classify_domains(cleaned, history)
        targeted = self.build_targeted_context(student, domains, cleaned)

        history_str = ""
        if history:
            turns = [f"{'Student' if h['role'] == 'user' else 'GradeWise Voice'}: {h['content']}" for h in history[-6:]]
            history_str = "\n=== RECENT CONVERSATION ===\n" + "\n".join(turns) + "\n"

        prompt = (
            "You are GradeWise Voice, the integrated intelligent voice companion inside GradeWise AI.\n"
            "Rules:\n"
            "1. Answer strictly using the verified student records below when discussing grades, CGPA, timetable, eligibility, or jobs.\n"
            "2. Never invent grades, courses, or claim you modified schedules/applications without confirmation.\n"
            "3. Keep your response concise, natural, and direct (2-4 sentences ideal for voice playback, using clean markdown for the panel).\n"
            "4. Understand follow-up questions using the recent conversation context.\n\n"
            f"=== VERIFIED CONTEXT ({', '.join(domains).upper()}) ===\n"
            f"{targeted['context_text']}\n"
            f"{history_str}\n"
            f"Student Query: {cleaned}"
        )

        result, err = gemini_service._execute_with_retry(prompt)
        if result and result.get("text"):
            display_text = result["text"]
            spoken_text = voice_response_formatter.to_spoken_text(display_text)
            model_used = result.get("model_used", Config.GEMINI_MODEL)
            self._persist_turn(student.id, cleaned, display_text)
            return {
                "success": True,
                "display_text": display_text,
                "spoken_text": spoken_text,
                "action": None,
                "domains_used": domains,
                "model_used": model_used,
            }

        # Deterministic academic projection fallback if Gemini is unavailable or missing key
        metrics = targeted.get("academic_metrics")
        if metrics and metrics.get("projection_note"):
            fallback_text = metrics["projection_note"]
            self._persist_turn(student.id, cleaned, fallback_text)
            return {
                "success": True,
                "display_text": fallback_text,
                "spoken_text": fallback_text,
                "action": None,
                "domains_used": domains,
                "model_used": "gradewise-deterministic-calc",
            }

        return {
            "success": False,
            "error": err or "GradeWise Voice is temporarily unavailable. Check your GEMINI_API_KEY configuration.",
            "code": "ai_unavailable",
            "status_code": 503,
        }

    def execute_confirmed_action(self, action_id: str, confirmed: bool, student=None) -> Dict[str, Any]:
        if not confirmed:
            return {"success": False, "error": "Action cancelled because confirmation was not provided.", "status_code": 400}

        if student is None:
            student = academic_service.get_or_create_default_student()

        if action_id == "create_study_schedule":
            result = scheduling_service.generate_and_save_timetable(student.id)
            return {
                "success": True,
                "action_id": action_id,
                "display_text": "Your Smart Weekly Study Timetable has been regenerated while respecting the 3.0h weekday and 6.0h weekend limits.",
                "spoken_text": "Your weekly study timetable has been generated and saved.",
                "navigate_to": "timetable.html",
                "details": result,
            }

        if action_id == "rebalance_timetable":
            result = scheduling_service.rebalance_missed_tasks(student.id)
            return {
                "success": True,
                "action_id": action_id,
                "display_text": "Incomplete study sessions have been rebalanced into available weekend buffer slots.",
                "spoken_text": "Your missed study sessions have been rebalanced into your weekend buffer.",
                "navigate_to": "timetable.html",
                "details": result,
            }

        if action_id == "generate_academic_report":
            return {
                "success": True,
                "action_id": action_id,
                "display_text": "Opening Gradebudy to generate your downloadable PDF Academic Report.",
                "spoken_text": "Opening Gradebudy to generate your academic report.",
                "navigate_to": "copilot.html?action=download_report",
            }

        return {"success": False, "error": f"Unknown or unsupported action '{action_id}'.", "status_code": 400}

    @staticmethod
    def _persist_turn(student_id: int, user_text: str, assistant_text: str) -> None:
        try:
            db.session.add(ChatMessage(student_id=student_id, role="user", content=user_text))
            db.session.add(ChatMessage(student_id=student_id, role="assistant", content=assistant_text))
            db.session.commit()
        except Exception as e:
            logger.warning("Failed to persist voice turn: %s", type(e).__name__)
            db.session.rollback()


voice_service = VoiceService()
