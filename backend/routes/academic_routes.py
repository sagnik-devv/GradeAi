from flask import Blueprint, request, jsonify
from backend.services.academic_service import academic_service
from backend.models.academic import SemesterRecord, SubjectRecord
from backend.models.student import Student
from backend.database.db import db

academic_bp = Blueprint("academic", __name__, url_prefix="/api/academic")

@academic_bp.route("/profile", methods=["GET"])
def get_profile():
    student = academic_service.get_or_create_default_student()
    profile = academic_service.get_full_profile(student.id)
    return jsonify({"success": True, "data": profile})

@academic_bp.route("/profile", methods=["POST"])
def update_profile():
    student = academic_service.get_or_create_default_student()
    data = request.get_json() or {}

    if "name" in data:
        student.name = str(data["name"]).strip()
    if "target_cgpa" in data:
        try:
            student.target_cgpa = float(data["target_cgpa"])
        except ValueError:
            pass
    if "current_semester" in data:
        try:
            student.current_semester = int(data["current_semester"])
        except ValueError:
            pass
    if "career_role" in data:
        student.career_role = str(data["career_role"]).strip()

    db.session.commit()
    profile = academic_service.get_full_profile(student.id)
    return jsonify({"success": True, "data": profile})

@academic_bp.route("/onboard", methods=["POST"])
def save_onboarding_route():
    student = academic_service.get_or_create_default_student()
    data = request.get_json() or {}

    current_semester = data.get("current_semester", 3)
    career_role = data.get("career_role", "Full Stack Software Engineer")
    previous_sgpas = data.get("previous_sgpas", {})

    profile, err = academic_service.save_onboarding(student.id, current_semester, career_role, previous_sgpas)
    if err:
        return jsonify({"success": False, "error": err}), 400

    return jsonify({
        "success": True,
        "message": f"Configured for Semester {current_semester} targeting {career_role}. Timetable generated!",
        "data": profile
    })

@academic_bp.route("/semesters", methods=["GET"])
def get_semesters():
    student = academic_service.get_or_create_default_student()
    semesters = SemesterRecord.query.filter_by(student_id=student.id).order_by(SemesterRecord.semester_number).all()
    return jsonify({
        "success": True,
        "count": len(semesters),
        "data": [s.to_dict(include_subjects=True) for s in semesters]
    })

@academic_bp.route("/semesters/<int:sem_num>", methods=["GET"])
def get_semester(sem_num):
    student = academic_service.get_or_create_default_student()
    semester = SemesterRecord.query.filter_by(student_id=student.id, semester_number=sem_num).first()
    if not semester:
        return jsonify({"success": False, "message": f"Semester {sem_num} record not found"}), 404
    return jsonify({"success": True, "data": semester.to_dict(include_subjects=True)})

@academic_bp.route("/semesters/<int:sem_num>/sync", methods=["POST"])
def sync_semester(sem_num):
    student = academic_service.get_or_create_default_student()
    data = request.get_json() or {}
    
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
        "current_cgpa": student.current_cgpa
    })

