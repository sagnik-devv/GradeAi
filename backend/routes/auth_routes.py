from flask import Blueprint, request, jsonify, session
from backend.services.auth_service import auth_service
from backend.services.academic_service import academic_service
from backend.utils.auth_utils import (
    get_authenticated_student,
    require_authenticated_student,
    get_or_create_csrf_token,
    verify_csrf_token,
)

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/csrf-token", methods=["GET"])
def csrf_token():
    return jsonify({"success": True, "csrf_token": get_or_create_csrf_token()})


@auth_bp.route("/me", methods=["GET"])
def me():
    student = get_authenticated_student()
    if not student:
        return jsonify({
            "success": True,
            "authenticated": False,
            "user": None,
            "csrf_token": get_or_create_csrf_token(),
        })
    return jsonify({
        "success": True,
        "authenticated": True,
        "user": student.to_dict(),
        "csrf_token": get_or_create_csrf_token(),
    })


@auth_bp.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    student, err, code = auth_service.register_student(
        full_name=data.get("full_name", ""),
        email=data.get("email", ""),
        password=data.get("password", ""),
        confirm_password=data.get("confirm_password", ""),
        optional_data={
            "university": data.get("university"),
            "degree": data.get("degree"),
            "specialization": data.get("specialization"),
            "current_semester": data.get("current_semester"),
            "graduation_year": data.get("graduation_year"),
            "career_role": data.get("career_role"),
        },
    )
    if err:
        return jsonify({"success": False, "error": err}), code

    session.clear()
    session.permanent = True
    session["user_id"] = student.id
    token = get_or_create_csrf_token()

    return jsonify({
        "success": True,
        "message": "Account created successfully.",
        "user": student.to_dict(),
        "csrf_token": token,
    }), 201


@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json(silent=True) or {}
    student, err = auth_service.authenticate_student(
        email=data.get("email", ""),
        password=data.get("password", ""),
    )
    if err:
        return jsonify({"success": False, "error": err}), 401

    session.clear()
    session.permanent = True
    session["user_id"] = student.id
    token = get_or_create_csrf_token()

    return jsonify({
        "success": True,
        "message": "Logged in successfully.",
        "user": student.to_dict(),
        "csrf_token": token,
    })


@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully."})


@auth_bp.route("/onboarding", methods=["POST"])
def save_onboarding():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    if not verify_csrf_token():
        return jsonify({"success": False, "error": "Invalid CSRF token."}), 403

    data = request.get_json(silent=True) or {}
    auth_service.update_onboarding_or_profile(student, data, mark_onboarded=True)
    return jsonify({
        "success": True,
        "message": "Onboarding saved.",
        "user": student.to_dict(),
    })


@auth_bp.route("/profile", methods=["PUT", "POST"])
def update_profile():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    if not verify_csrf_token():
        return jsonify({"success": False, "error": "Invalid CSRF token."}), 403

    data = request.get_json(silent=True) or {}
    auth_service.update_onboarding_or_profile(student, data, mark_onboarded=False)
    profile = academic_service.get_full_profile(student.id)
    return jsonify({
        "success": True,
        "message": "Profile updated.",
        "user": student.to_dict(),
        "data": profile,
    })


@auth_bp.route("/migrate-local", methods=["POST"])
def migrate_local():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    if not verify_csrf_token():
        return jsonify({"success": False, "error": "Invalid CSRF token."}), 403

    payload = request.get_json(silent=True) or {}
    result = auth_service.migrate_local_academic_data(student, payload)
    return jsonify({"success": True, **result})
