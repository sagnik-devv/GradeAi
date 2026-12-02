from flask import Blueprint, request, jsonify
from backend.utils.auth_utils import require_authenticated_student
from backend.services.academic_service import academic_service
from backend.services.job_service import job_service

job_bp = Blueprint("jobs", __name__, url_prefix="/api/jobs")

@job_bp.route("", methods=["GET"])
def get_jobs():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    query = request.args.get("query", "").strip() or None
    category = request.args.get("category", "").strip() or None
    location = request.args.get("location", "").strip() or None
    work_mode = request.args.get("work_mode", "").strip() or None
    employment_type = request.args.get("employment_type", "").strip() or None
    experience_level = request.args.get("experience_level", "").strip() or None
    page = int(request.args.get("page", 1))
    per_page = int(request.args.get("per_page") or request.args.get("limit") or 12)

    data = job_service.list_jobs(
        query=query,
        category=category,
        location=location,
        work_mode=work_mode,
        employment_type=employment_type,
        experience_level=experience_level,
        page=page,
        per_page=per_page,
        student_id=student.id
    )
    jobs_list = data.get("jobs", [])
    return jsonify({
        "success": True,
        "jobs": jobs_list,
        "count": len(jobs_list),
        "total": data.get("total", len(jobs_list)),
        "pages": data.get("pages", 1),
        "page": data.get("page", 1),
        "data": data
    })

@job_bp.route("/sync-live", methods=["GET", "POST"])
def sync_live_jobs():
    req_json = request.get_json() if request.is_json else {}
    query = request.args.get("query") or req_json.get("query")
    category = request.args.get("category") or req_json.get("category")
    location = request.args.get("location") or req_json.get("location") or "India"
    limit = int(request.args.get("limit") or req_json.get("limit") or 20)

    try:
        from backend.integrations.job_providers.jooble_provider import jooble_provider
        new_count, jobs = job_service.sync_jooble_jobs(query=query, category=category, location=location, limit=limit)
        if not jobs and jooble_provider.last_error:
            return jsonify({
                "success": False,
                "error": jooble_provider.last_error,
                "new_added": 0,
                "total_returned": 0,
                "provider": "Jooble API",
                "jobs": []
            }), 200
        return jsonify({
            "success": True,
            "new_added": new_count,
            "total_returned": len(jobs),
            "provider": "Jooble API",
            "jobs": jobs,
            "data": jobs
        })
    except Exception as e:
        print(f"Error in sync_live_jobs route: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "new_added": 0,
            "total_returned": 0,
            "jobs": []
        }), 200

@job_bp.route("/recommended", methods=["GET"])
def get_recommended_jobs():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    limit = int(request.args.get("limit", 6))
    jobs = job_service.get_recommended_jobs(student.id, limit=limit)
    return jsonify({"success": True, "count": len(jobs), "jobs": jobs, "data": jobs})

@job_bp.route("/saved", methods=["GET"])
def get_saved_jobs():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    saved = job_service.get_saved_jobs(student.id)
    return jsonify({"success": True, "count": len(saved), "saved_jobs": saved, "data": saved})

@job_bp.route("/<job_id>", methods=["GET"])
def get_job_detail(job_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    job = job_service.get_job_by_id(job_id, student_id=student.id)
    if not job:
        return jsonify({"success": False, "error": "Job not found"}), 404
    return jsonify({"success": True, "job": job, "data": job})

@job_bp.route("/<job_id>/save", methods=["POST"])
@job_bp.route("/<job_id>/bookmark", methods=["POST"])
def toggle_save_job(job_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    # Check if already saved
    saved_list = job_service.get_saved_jobs(student.id)
    is_already_saved = any(str(j.get("id")) == str(job_id) for j in saved_list)
    
    if is_already_saved:
        ok, msg = job_service.unbookmark_job(student.id, job_id)
        saved_state = False
    else:
        ok, msg = job_service.bookmark_job(student.id, job_id)
        saved_state = True
        
    return jsonify({"success": ok, "saved": saved_state, "message": msg})

@job_bp.route("/<job_id>/bookmark", methods=["DELETE"])
def unbookmark_job(job_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    ok, msg = job_service.unbookmark_job(student.id, job_id)
    if not ok:
        return jsonify({"success": False, "error": msg}), 400
    return jsonify({"success": True, "message": msg})
