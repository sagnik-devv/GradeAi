import secrets
from functools import wraps
from flask import session, request, jsonify, current_app
from backend.database.db import db
from backend.models.student import Student


def get_or_create_csrf_token() -> str:
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


def verify_csrf_token() -> bool:
    if current_app.config.get("WTF_CSRF_ENABLED") is False or current_app.config.get("TESTING"):
        return True
    expected = session.get("csrf_token")
    if not expected:
        return True  # No session CSRF established yet (e.g. initial login/register)
    provided = request.headers.get("X-CSRF-Token") or (request.get_json(silent=True) or {}).get("csrf_token")
    return bool(provided and secrets.compare_digest(str(expected), str(provided)))


def get_authenticated_student():
    user_id = session.get("user_id")
    if not user_id:
        return None
    try:
        return db.session.get(Student, int(user_id))
    except (ValueError, TypeError):
        return None


def require_authenticated_student():
    """
    Returns (student, None) if authenticated and authorized.
    Returns (None, (response, status_code)) if unauthenticated (401)
    or attempting cross-user access via student_id parameter (403).
    """
    student = get_authenticated_student()
    if not student:
        return None, (
            jsonify({
                "success": False,
                "error": "Authentication required. Please log in.",
                "code": "AUTH_REQUIRED",
            }),
            401,
        )

    # Strict user-level data isolation: reject explicit cross-user student_id attempts
    req_sid = request.args.get("student_id")
    if req_sid is None and request.is_json:
        body = request.get_json(silent=True) or {}
        if "student_id" in body:
            req_sid = body.get("student_id")

    if req_sid is not None and str(req_sid).strip() != "":
        try:
            if int(req_sid) != student.id:
                return None, (
                    jsonify({
                        "success": False,
                        "error": "Forbidden: cannot access another student's academic records.",
                        "code": "FORBIDDEN_CROSS_USER",
                    }),
                    403,
                )
        except (ValueError, TypeError):
            return None, (jsonify({"success": False, "error": "Invalid student_id."}), 400)

    return student, None


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        student, err_resp = require_authenticated_student()
        if err_resp:
            return err_resp
        return fn(student, *args, **kwargs)
    return wrapper
