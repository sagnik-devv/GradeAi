from flask import Blueprint, request, jsonify
from backend.utils.auth_utils import require_authenticated_student
from backend.services.academic_service import academic_service
from backend.services.application_service import application_service

application_bp = Blueprint("applications", __name__, url_prefix="/api/applications")

@application_bp.route("", methods=["GET"])
def list_applications():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    status_filter = request.args.get("status")
    apps = application_service.list_applications(student.id, status=status_filter)
    return jsonify({"success": True, "count": len(apps), "applications": apps, "data": apps})

@application_bp.route("", methods=["POST"])
@application_bp.route("/create", methods=["POST"])
def create_application():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = request.get_json() or {}
    app, err = application_service.create_application(student.id, data)
    if err:
        return jsonify({"success": False, "error": err}), 400
    return jsonify({
        "success": True,
        "application_id": app.id,
        "application": app.to_dict(),
        "data": app.to_dict()
    }), 201

@application_bp.route("/analytics", methods=["GET"])
def get_analytics():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    analytics = application_service.get_analytics(student.id)
    analytics["total_tracked"] = analytics.get("total_applications", 0)
    analytics["by_status"] = analytics.get("pipeline_by_stage", {})
    return jsonify({"success": True, "analytics": analytics, "data": analytics})

@application_bp.route("/<int:app_id>/status", methods=["PUT", "PATCH"])
def update_application_status(app_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = request.get_json() or {}
    new_status = data.get("status")
    if not new_status:
        return jsonify({"success": False, "error": "Status is required"}), 400

    app, err = application_service.update_status(app_id, student.id, new_status)
    if err:
        return jsonify({"success": False, "error": err}), 400
    return jsonify({"success": True, "application": app.to_dict(), "data": app.to_dict()})

@application_bp.route("/<int:app_id>", methods=["GET"])
def get_application(app_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    app = application_service.get_application(app_id, student.id)
    if not app:
        return jsonify({"success": False, "error": "Application not found"}), 404
    return jsonify({"success": True, "application": app.to_dict(), "data": app.to_dict()})

@application_bp.route("/<int:app_id>", methods=["DELETE"])
def delete_application(app_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    ok, msg = application_service.delete_application(app_id, student.id)
    if not ok:
        return jsonify({"success": False, "error": msg}), 400
    return jsonify({"success": True, "message": msg})
