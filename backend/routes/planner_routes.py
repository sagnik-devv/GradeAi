from flask import Blueprint, request, jsonify
from datetime import datetime
from backend.utils.auth_utils import require_authenticated_student
from backend.services.academic_service import academic_service
from backend.services.scheduling_service import scheduling_service
from backend.services.certification_service import certification_service
from backend.models.tasks import StudyTask
from backend.models.academic import SubjectRecord
from backend.database.db import db

planner_bp = Blueprint("planner", __name__, url_prefix="/api/planner")

@planner_bp.route("", methods=["GET"])
def get_planner():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = scheduling_service.get_weekly_calendar_and_tasks(student.id)
    return jsonify({"success": True, "data": data})

@planner_bp.route("/generate", methods=["POST"])
def generate_plan():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    req_data = request.get_json() or {}
    use_gemini = req_data.get("use_gemini", True)
    
    plan, model_used = scheduling_service.generate_intelligent_plan(student.id, use_gemini=use_gemini)
    data = scheduling_service.get_weekly_calendar_and_tasks(student.id)
    
    return jsonify({
        "success": True,
        "message": "Personalized study plan intelligently curated.",
        "ai_model_used": model_used,
        "data": data
    })

@planner_bp.route("/selected-certifications", methods=["GET"])
def get_selected_certifications():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    selected = scheduling_service.get_selected_certifications(student.id)
    return jsonify({
        "success": True,
        "selected_certifications": selected,
        "count": len(selected)
    })

@planner_bp.route("/certifications/select", methods=["POST"])
def select_certification():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    req_data = request.get_json() or {}
    cert_id = req_data.get("cert_id")
    if not cert_id:
        return jsonify({"success": False, "message": "cert_id is required"}), 400

    cert_dict, msg = scheduling_service.select_certification(student.id, cert_id)
    if not cert_dict:
        return jsonify({"success": False, "message": msg}), 404

    # Optionally auto-generate tasks if requested
    auto_schedule = req_data.get("auto_schedule", False)
    if auto_schedule:
        scheduling_service.schedule_certification_task(student.id, cert_id)

    updated_planner = scheduling_service.get_weekly_calendar_and_tasks(student.id)
    return jsonify({
        "success": True,
        "message": msg,
        "certification": cert_dict,
        "planner_data": updated_planner
    })

@planner_bp.route("/certifications/<string:cert_id>", methods=["DELETE"])
def remove_selected_certification(cert_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    success, msg = scheduling_service.remove_selected_certification(student.id, cert_id)
    if not success:
        return jsonify({"success": False, "message": msg}), 404

    updated_planner = scheduling_service.get_weekly_calendar_and_tasks(student.id)
    return jsonify({
        "success": True,
        "message": msg,
        "planner_data": updated_planner
    })

@planner_bp.route("/certifications/<string:cert_id>/progress", methods=["PATCH"])
def update_certification_progress(cert_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    req_data = request.get_json() or {}
    progress_pct = req_data.get("progress_pct", 0.0)
    status = req_data.get("status")

    cert_dict, err = scheduling_service.update_certification_progress(
        student.id, cert_id, progress_pct=progress_pct, status=status
    )
    if err:
        return jsonify({"success": False, "message": err}), 404

    return jsonify({
        "success": True,
        "message": "Certification progress updated successfully.",
        "certification": cert_dict
    })

@planner_bp.route("/certifications", methods=["GET"])
def get_certifications():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    domain = request.args.get("domain", student.career_role)
    certs = certification_service.get_certifications_for_domain(domain)
    all_domains = certification_service.DOMAINS
    selected_certs = scheduling_service.get_selected_certifications(student.id)
    selected_ids = {c["cert_id"] for c in selected_certs}

    # Annotate catalog items with selected status
    annotated = []
    for c in certs:
        c_copy = dict(c)
        c_copy["is_selected"] = c["id"] in selected_ids
        annotated.append(c_copy)

    return jsonify({
        "success": True,
        "domain": domain,
        "available_domains": all_domains,
        "certifications": annotated,
        "count": len(annotated)
    })

@planner_bp.route("/certifications/schedule", methods=["POST"])
def schedule_certification():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    req_data = request.get_json() or {}
    cert_id = req_data.get("cert_id")
    day_name = req_data.get("day")
    time_window = req_data.get("time")

    if not cert_id:
        return jsonify({"success": False, "message": "cert_id is required"}), 400

    task, err = scheduling_service.schedule_certification_task(
        student_id=student.id,
        cert_id=cert_id,
        preferred_day=day_name,
        preferred_time=time_window
    )
    if err:
        return jsonify({"success": False, "message": err}), 400

    updated_planner = scheduling_service.get_weekly_calendar_and_tasks(student.id)
    return jsonify({
        "success": True,
        "message": "Certification preparation session scheduled successfully.",
        "task": task.to_dict(),
        "planner_data": updated_planner
    })

@planner_bp.route("/tasks", methods=["POST"])
def add_task():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    req_data = request.get_json() or {}

    title = req_data.get("title", "").strip()
    subject_code = req_data.get("subject_code", "GEN").strip()
    day_name = req_data.get("day", "Mon")
    time_window = req_data.get("time", "05:30 PM - 07:00 PM (1.5h)")
    priority = req_data.get("priority", "medium")
    duration = float(req_data.get("duration_hours", 1.5))
    is_backlog = bool(req_data.get("is_backlog", False))
    is_cert = bool(req_data.get("is_certification", False)) or (subject_code == "CAREER")

    if not title:
        return jsonify({"success": False, "message": "Task title is required"}), 400

    # Enforce strict daily cap
    max_limit = scheduling_service.WEEKEND_MAX_HOURS if day_name in ["Sat", "Sun"] else scheduling_service.WEEKDAY_MAX_HOURS
    day_tasks = StudyTask.query.filter_by(student_id=student.id, day_name=day_name).all()
    current_day_hours = sum(t.duration_hours for t in day_tasks)
    if (current_day_hours + duration) > (max_limit + 0.05):
        return jsonify({
            "success": False,
            "message": f"Cannot add session: {day_name} would exceed the strict {max_limit}h/day limit ({current_day_hours:.1f}h currently scheduled)."
        }), 400

    plan = scheduling_service.get_or_create_active_plan(student.id)

    task = StudyTask(
        study_plan_id=plan.id,
        student_id=student.id,
        title=title,
        subject_code=subject_code,
        topic=title,
        scheduled_date=datetime.utcnow().strftime("%Y-%m-%d"),
        day_name=day_name,
        time_window=time_window,
        duration_hours=duration,
        priority=priority,
        status="pending",
        task_type="backlog" if is_backlog else ("certification" if is_cert else "academic"),
        is_backlog=is_backlog,
        is_certification=is_cert,
        semester_number=student.current_semester or 3
    )
    db.session.add(task)
    db.session.commit()

    return jsonify({
        "success": True,
        "message": f"Task '{title}' added to study schedule.",
        "task": task.to_dict()
    })

@planner_bp.route("/tasks/<int:task_id>", methods=["PATCH"])
def update_task(task_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    task = StudyTask.query.filter_by(id=task_id, student_id=student.id).first()
    if not task:
        return jsonify({"success": False, "message": "Task not found"}), 404

    req_data = request.get_json() or {}

    if "completed" in req_data:
        is_completed = bool(req_data["completed"])
        task.status = "completed" if is_completed else "pending"
        task.completed_at = datetime.utcnow() if is_completed else None
    
    if "day" in req_data:
        task.day_name = str(req_data["day"])
    if "time" in req_data:
        task.time_window = str(req_data["time"])
    if "title" in req_data:
        task.title = str(req_data["title"])
    if "priority" in req_data:
        task.priority = str(req_data["priority"])
    if "status" in req_data:
        task.status = str(req_data["status"])

    db.session.commit()
    return jsonify({
        "success": True,
        "message": "Task updated successfully.",
        "task": task.to_dict()
    })

@planner_bp.route("/tasks/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    task = StudyTask.query.filter_by(id=task_id, student_id=student.id).first()
    if not task:
        return jsonify({"success": False, "message": "Task not found"}), 404

    db.session.delete(task)
    db.session.commit()
    return jsonify({"success": True, "message": "Task deleted successfully."})

@planner_bp.route("/reschedule", methods=["POST"])
def reschedule():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    result = scheduling_service.reschedule_missed_tasks_adaptively(student.id)
    updated_planner = scheduling_service.get_weekly_calendar_and_tasks(student.id)
    
    return jsonify({
        "success": result["success"],
        "message": result["message"],
        "planner_data": updated_planner
    })
