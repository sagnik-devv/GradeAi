from flask import Blueprint, request, jsonify
from backend.services.academic_service import academic_service
from backend.models.academic import SemesterRecord
from backend.database.db import db
from backend.utils.auth_utils import require_authenticated_student

academic_bp = Blueprint("academic", __name__, url_prefix="/api/academic")


@academic_bp.route("/profile", methods=["GET"])
def get_profile():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    profile = academic_service.get_full_profile(student.id)
    return jsonify({"success": True, "data": profile})


@academic_bp.route("/profile", methods=["POST", "PUT"])
def update_profile():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = request.get_json(silent=True) or {}

    if "name" in data and str(data["name"]).strip():
        student.name = str(data["name"]).strip()
    if "target_cgpa" in data:
        try:
            student.target_cgpa = float(data["target_cgpa"])
        except (ValueError, TypeError):
            pass
    if "current_semester" in data:
        try:
            student.current_semester = int(data["current_semester"])
        except (ValueError, TypeError):
            pass
    if "career_role" in data:
        student.career_role = str(data["career_role"]).strip()

    db.session.commit()
    profile = academic_service.get_full_profile(student.id)
    return jsonify({"success": True, "data": profile})


@academic_bp.route("/summary", methods=["GET"])
def get_summary():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    profile = academic_service.get_full_profile(student.id)
    return jsonify({
        "success": True,
        "data": {
            "current_cgpa": profile["current_cgpa"],
            "completed_credits": profile["total_credits"],
            "target_cgpa": profile["target_cgpa"],
            "total_semesters_recorded": profile["total_semesters_recorded"],
            "health_score": profile["health_score"],
            "semesters": profile["semesters"],
        },
    })


@academic_bp.route("/cgpa", methods=["GET"])
def get_cgpa():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    semesters = SemesterRecord.query.filter_by(student_id=student.id).order_by(SemesterRecord.semester_number).all()
    completed = [s for s in semesters if (s.sgpa or 0) > 0 and (s.total_credits or 0) > 0]
    total_credits = round(sum(s.total_credits for s in completed), 1)
    cgpa = academic_service.recalculate_student_cgpa(student.id)
    db.session.commit()
    return jsonify({
        "success": True,
        "current_cgpa": cgpa,
        "completed_credits": total_credits,
        "semesters": [
            {
                "semester_number": s.semester_number,
                "sgpa": round(s.sgpa, 2),
                "total_credits": round(s.total_credits, 1),
            }
            for s in completed
        ],
    })


@academic_bp.route("/onboard", methods=["POST"])
def save_onboarding_route():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = request.get_json(silent=True) or {}

    current_semester = data.get("current_semester", 3)
    career_role = data.get("career_role", "Full Stack Software Engineer")
    previous_sgpas = data.get("previous_sgpas", {})

    profile, err = academic_service.save_onboarding(student.id, current_semester, career_role, previous_sgpas)
    if err:
        return jsonify({"success": False, "error": err}), 400

    return jsonify({
        "success": True,
        "message": f"Configured for Semester {current_semester} targeting {career_role}. Timetable generated!",
        "data": profile,
    })


@academic_bp.route("/semesters", methods=["GET"])
def get_semesters():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    semesters = SemesterRecord.query.filter_by(student_id=student.id).order_by(SemesterRecord.semester_number).all()
    return jsonify({
        "success": True,
        "count": len(semesters),
        "data": [s.to_dict(include_subjects=True) for s in semesters],
    })


@academic_bp.route("/semester/<int:sem_num>", methods=["GET"])
@academic_bp.route("/semesters/<int:sem_num>", methods=["GET"])
def get_semester(sem_num):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    semester = SemesterRecord.query.filter_by(student_id=student.id, semester_number=sem_num).first()
    if not semester:
        return jsonify({"success": False, "message": f"Semester {sem_num} record not found"}), 404
    return jsonify({"success": True, "data": semester.to_dict(include_subjects=True)})


@academic_bp.route("/semester/<int:sem_num>", methods=["PUT"])
@academic_bp.route("/semesters/<int:sem_num>/sync", methods=["POST", "PUT"])
def sync_semester(sem_num):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = request.get_json(silent=True) or {}

    track_or_cycle = data.get("track_or_cycle", "default")
    subjects = data.get("subjects", [])

    if not subjects:
        return jsonify({"success": False, "message": "No subjects provided for synchronization"}), 400

    sem_record, err = academic_service.sync_semester_marks(student.id, sem_num, track_or_cycle, subjects)
    if err:
        return jsonify({"success": False, "error": err}), 400

    return jsonify({
        "success": True,
        "message": f"Semester {sem_num} marks synchronized successfully to GradeWise database.",
        "data": sem_record.to_dict(include_subjects=True),
        "current_cgpa": student.current_cgpa,
    })


@academic_bp.route("/semester/<int:sem_num>", methods=["DELETE"])
@academic_bp.route("/semesters/<int:sem_num>", methods=["DELETE"])
def delete_semester(sem_num):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    new_cgpa = academic_service.reset_semester_marks(student.id, sem_num)
    return jsonify({
        "success": True,
        "message": f"Semester {sem_num} records reset.",
        "current_cgpa": new_cgpa,
    })


@academic_bp.route("/subjects", methods=["POST"])
def upsert_subject():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = request.get_json(silent=True) or {}
    try:
        sem_num = int(data.get("semester_number", data.get("semester_id", 1)))
    except (ValueError, TypeError):
        return jsonify({"success": False, "error": "Invalid semester_number."}), 400

    sub_record, err = academic_service.upsert_single_subject(student.id, sem_num, data)
    if err:
        return jsonify({"success": False, "error": err}), 400

    return jsonify({
        "success": True,
        "data": sub_record.to_dict(),
        "current_cgpa": student.current_cgpa,
    }), 201
