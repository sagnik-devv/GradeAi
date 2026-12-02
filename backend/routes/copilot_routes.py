import logging
import time
from datetime import datetime
from flask import Blueprint, request, jsonify
from backend.utils.auth_utils import require_authenticated_student
from backend.services.academic_service import academic_service
from backend.services.scheduling_service import scheduling_service
from backend.services.gemini_service import gemini_service
from backend.models.academic import SemesterRecord, SubjectRecord
from backend.models.tasks import StudyTask
from backend.models.chat import ChatMessage
from backend.ml.predict_sgpa import predictor
from backend.ml.cluster_subjects import clusterer
from backend.database.db import db

logger = logging.getLogger("GradeWise.CopilotRoutes")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

copilot_bp = Blueprint("copilot", __name__, url_prefix="/api/copilot")

DAILY_QUESTION_LIMIT = 3

@copilot_bp.route("/gemini-status", methods=["GET"])
def get_gemini_status():
    status = gemini_service.check_connection()
    return jsonify({
        "success": True,
        "connection": status
    })

@copilot_bp.route("/tokens", methods=["GET"])
def get_tokens_status():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    today_str = datetime.utcnow().strftime("%Y-%m-%d")

    if student.last_query_date != today_str:
        student.last_query_date = today_str
        student.daily_queries_used = 0
        db.session.commit()

    used = student.daily_queries_used or 0
    tokens_left = max(0, DAILY_QUESTION_LIMIT - used)

    return jsonify({
        "success": True,
        "daily_limit": DAILY_QUESTION_LIMIT,
        "queries_used": used,
        "tokens_left": tokens_left,
        "resets_at": "Midnight (00:00 UTC)"
    })

@copilot_bp.route("/chat", methods=["POST"])
def chat():
    start_time = time.time()
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    req_data = request.get_json() or {}
    user_message = req_data.get("message", "").strip()

    logger.info(f"Incoming chatbot request from Student ID {student.id}: '{user_message[:60]}...'")

    if not user_message:
        return jsonify({
            "success": False,
            "message": "Message cannot be empty.",
            "error": "Message cannot be empty."
        }), 400

    # Check Daily Token Limit (3 questions per day to conserve AI quota)
    today_str = datetime.utcnow().strftime("%Y-%m-%d")
    if student.last_query_date != today_str:
        student.last_query_date = today_str
        student.daily_queries_used = 0

    used = student.daily_queries_used or 0
    if used >= DAILY_QUESTION_LIMIT:
        logger.warning(f"Student ID {student.id} exceeded daily token limit ({used}/{DAILY_QUESTION_LIMIT}).")
        return jsonify({
            "success": False,
            "error": f"Daily Question Limit Reached ({DAILY_QUESTION_LIMIT}/{DAILY_QUESTION_LIMIT} used today). You can ask {DAILY_QUESTION_LIMIT} questions per day to conserve AI quota. Your tokens will refresh tomorrow!",
            "tokens_left": 0,
            "daily_limit": DAILY_QUESTION_LIMIT
        }), 429

    # 1. Fetch real student academic context from database
    semesters = SemesterRecord.query.filter_by(student_id=student.id).order_by(SemesterRecord.semester_number).all()
    all_subjects = SubjectRecord.query.filter_by(student_id=student.id).all()
    tasks = StudyTask.query.filter_by(student_id=student.id).all()

    # Active Semester Coursework
    current_sem, current_courses = scheduling_service.get_current_semester_courses(student)
    if current_courses:
        courses_str = "\n".join([f"- {c['code']}: {c['name']} ({c['credits']} Credits)" for c in current_courses])
    else:
        courses_str = "No active semester courses enrolled yet."

    # Unresolved Backlogs
    backlogs = scheduling_service.get_unresolved_backlogs(student)
    if backlogs:
        backlogs_str = "\n".join([
            f"- [BACKLOG] {b['code']}: {b['name']} (Original Sem: {b.get('original_semester')}, Attempt: {b.get('attempts', 1)}, Priority: {b.get('priority', 'high').upper()})"
            for b in backlogs
        ])
    else:
        backlogs_str = "None (Clean academic record - No unresolved backlogs)."

    # Selected Industry Certifications
    selected_certs = scheduling_service.get_selected_certifications(student.id)
    if selected_certs:
        certs_str = "\n".join([
            f"- {c['title']} ({c.get('provider', 'Industry')}) - Progress: {c.get('progress_pct', 0):.0f}% ({c.get('status', 'in_progress')})"
            for c in selected_certs
        ])
    else:
        certs_str = "None currently selected."

    # Weekly Timetable Schedule & Constraints
    weekly_data = scheduling_service.get_weekly_calendar_and_tasks(student.id)
    summary = weekly_data.get("summary", {})
    calendar = weekly_data.get("calendar", [])
    day_summaries = ", ".join([f"{d['name']}: {d['hours']}h" for d in calendar]) if calendar else "Not generated"
    timetable_str = (
        f"Total Weekly Load: {summary.get('total_weekly_hours', 0.0)}h / week\n"
        f"Weekday Limits: Max 3.0h/day outside 9-5 classes (05:30 PM - 09:00 PM). Compliant: {summary.get('weekday_compliance', True)}\n"
        f"Weekend Limits: Max 6.0h/day for deep work and certifications (09:30 AM - 07:00 PM). Compliant: {summary.get('weekend_compliance', True)}\n"
        f"Daily Allocations: {day_summaries}"
    )

    # Historical Semesters Summary
    if semesters:
        sem_lines = []
        for s in semesters:
            sub_strs = [f"{sub.code} ({sub.name}): {sub.total_marks:.1f}/{sub.max_marks:.0f} (Grade: {sub.grade or 'N/A'})" for sub in s.subjects.all()]
            sem_lines.append(f"Semester {s.semester_number} (SGPA: {s.sgpa:.2f}, Credits: {s.total_credits:.1f}):\n  - " + "\n  - ".join(sub_strs))
        semesters_summary = "\n\n".join(sem_lines)
    else:
        semesters_summary = "No semester marks recorded yet in GradeWise database."

    # Machine Learning Forecast Context
    pred_res = predictor.predict(student, semesters)
    ml_forecast = f"SGPA: {pred_res['predicted_sgpa']} ({pred_res['confidence']})" if pred_res.get("has_prediction") else "Insufficient semester records."

    # K-Means Clusters Context
    cluster_res = clusterer.analyze_subjects(all_subjects)
    if cluster_res.get("has_clusters"):
        clusters = cluster_res["clusters"]
        cluster_summary = (
            f"Strong ({len(clusters['Strong Performance'])}): {[s['code'] for s in clusters['Strong Performance']]}; "
            f"Average ({len(clusters['Average Performance'])}): {[s['code'] for s in clusters['Average Performance']]}; "
            f"Needs Improvement ({len(clusters['Needs Improvement'])}): {[s['code'] for s in clusters['Needs Improvement']]}"
        )
    else:
        cluster_summary = "No subjects to cluster."

    # Tasks Context
    pending_tasks = [t for t in tasks if t.status == "pending"]
    completed_tasks = [t for t in tasks if t.status == "completed"]
    missed_tasks = [t for t in tasks if t.status == "missed"]
    missed_str = ", ".join([t.title for t in missed_tasks]) if missed_tasks else "None"

    academic_context = {
        "student_name": student.name,
        "program": student.program,
        "current_semester": current_sem,
        "career_role": student.career_role or "Full Stack Software Engineer",
        "current_cgpa": student.current_cgpa if student.current_cgpa > 0 else "0.0 (No marks saved yet)",
        "target_cgpa": student.target_cgpa,
        "total_credits": sum(s.total_credits for s in semesters),
        "current_courses_summary": courses_str,
        "backlogs_summary": backlogs_str,
        "selected_certs_summary": certs_str,
        "timetable_summary": timetable_str,
        "semesters_summary": semesters_summary,
        "ml_predicted_sgpa": ml_forecast,
        "subject_clusters": cluster_summary,
        "pending_tasks_count": len(pending_tasks),
        "completed_tasks_count": len(completed_tasks),
        "overdue_tasks_summary": missed_str
    }

    # Retrieve recent dialogue history for conversation continuity
    recent_msgs = ChatMessage.query.filter_by(student_id=student.id).order_by(ChatMessage.created_at.desc()).limit(8).all()
    recent_msgs.reverse()
    conversation_history = [{"role": m.role, "content": m.content} for m in recent_msgs]

    # 2. Call real Gemini API
    ai_result = gemini_service.generate_chat_response(user_message, academic_context, conversation_history)

    duration = round(time.time() - start_time, 2)

    if not ai_result["success"]:
        err_msg = ai_result.get("error", "Failed to communicate with AI Copilot service.")
        logger.error(f"Gemini generation failed for Student ID {student.id} after {duration}s: {err_msg}")
        return jsonify({
            "success": False,
            "error": err_msg,
            "message": err_msg
        }), 503

    bot_reply = ai_result["reply"]
    model_name = ai_result.get("model_used", "gemini-3.5-flash-lite")
    logger.info(f"Gemini generation succeeded for Student ID {student.id} in {duration}s using {model_name}.")

    # 3. Deduct Token on successful AI response
    student.daily_queries_used = (student.daily_queries_used or 0) + 1
    tokens_remaining = max(0, DAILY_QUESTION_LIMIT - student.daily_queries_used)

    # 4. Persist conversation in database
    user_msg_db = ChatMessage(student_id=student.id, role="user", content=user_message)
    bot_msg_db = ChatMessage(student_id=student.id, role="assistant", content=bot_reply)
    db.session.add(user_msg_db)
    db.session.add(bot_msg_db)
    db.session.commit()

    # Consistent unified payload supporting reply, response, and data.reply
    return jsonify({
        "success": True,
        "response": bot_reply,
        "reply": bot_reply,
        "model_used": model_name,
        "duration_seconds": duration,
        "tokens_left": tokens_remaining,
        "daily_limit": DAILY_QUESTION_LIMIT,
        "data": {
            "response": bot_reply,
            "reply": bot_reply,
            "model_used": model_name,
            "tokens_left": tokens_remaining,
            "daily_limit": DAILY_QUESTION_LIMIT
        }
    })

@copilot_bp.route("/chat/reset", methods=["POST"])
@copilot_bp.route("/history/reset", methods=["POST"])
@copilot_bp.route("/history", methods=["DELETE"])
def clear_chat_history():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    ChatMessage.query.filter_by(student_id=student.id).delete()
    
    req_data = request.get_json(silent=True) or {}
    reset_tokens = req_data.get("reset_tokens", True)
    if reset_tokens:
        student.daily_queries_used = 0
        
    db.session.commit()
    logger.info(f"Cleared chat history for Student ID {student.id} (reset_tokens={reset_tokens}).")
    return jsonify({
        "success": True,
        "message": "Conversation history reset successfully.",
        "tokens_left": DAILY_QUESTION_LIMIT,
        "daily_limit": DAILY_QUESTION_LIMIT
    })

@copilot_bp.route("/history", methods=["GET"])
def get_chat_history():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    messages = ChatMessage.query.filter_by(student_id=student.id).order_by(ChatMessage.created_at.asc()).all()
    return jsonify({
        "success": True,
        "count": len(messages),
        "messages": [m.to_dict() for m in messages]
    })
