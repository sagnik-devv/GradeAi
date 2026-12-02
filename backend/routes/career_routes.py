from flask import Blueprint, request, jsonify
from backend.utils.auth_utils import require_authenticated_student
from backend.services.academic_service import academic_service
from backend.services.career_service import career_service
from backend.database.db import db

career_bp = Blueprint("career", __name__, url_prefix="/api/career")

@career_bp.route("/dashboard", methods=["GET"])
def get_career_dashboard():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = career_service.get_dashboard_data(student.id)
    return jsonify({
        "success": True,
        "student": data.get("student"),
        "career_profile": data.get("career_profile"),
        "readiness": {
            "score": data.get("readiness_score", 74),
            "band": data.get("readiness_band", "Good Candidate Profile")
        },
        "stats": data.get("statistics", {}),
        "recommended_jobs": data.get("recommended_jobs", []),
        "recent_applications": data.get("recent_applications", []),
        "active_resume": data.get("resume_status", {}),
        "upcoming_deadlines": data.get("upcoming_deadlines", []),
        "recommendations": data.get("career_recommendations", []),
        "data": data
    })

@career_bp.route("/profile", methods=["GET"])
def get_career_profile():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    profile = career_service.get_or_create_career_profile(student.id)
    return jsonify({"success": True, "data": profile.to_dict()})

@career_bp.route("/profile", methods=["PUT", "POST"])
def update_career_profile():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    profile = career_service.get_or_create_career_profile(student.id)
    data = request.get_json() or {}

    if "target_role" in data:
        profile.target_role = data["target_role"]
        student.career_role = data["target_role"]
    if "preferred_locations" in data:
        profile.set_preferred_locations(data["preferred_locations"])
    if "career_interests" in data:
        profile.set_career_interests(data["career_interests"])
    if "graduation_year" in data:
        try:
            profile.graduation_year = int(data["graduation_year"])
        except ValueError:
            pass
    if "skills" in data:
        profile.set_skills(data["skills"])
    if "bio" in data:
        profile.bio = data["bio"]
    if "linkedin_url" in data:
        profile.linkedin_url = data["linkedin_url"]
    if "github_url" in data:
        profile.github_url = data["github_url"]
    if "portfolio_url" in data:
        profile.portfolio_url = data["portfolio_url"]

    db.session.commit()
    career_service.calculate_readiness_score(student.id)
    return jsonify({"success": True, "data": profile.to_dict()})

@career_bp.route("/recommendations", methods=["GET"])
def get_career_recommendations():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    profile = career_service.get_or_create_career_profile(student.id)
    score = career_service.calculate_readiness_score(student.id)
    recs = career_service.generate_career_recommendations(student, profile, score)
    return jsonify({"success": True, "data": recs})
