import os
from flask import Blueprint, request, jsonify, send_file
from backend.utils.auth_utils import require_authenticated_student
from backend.services.academic_service import academic_service
from backend.services.resume_service import resume_service
from backend.services.resume_ai_service import resume_ai_service
from backend.config import Config

resume_bp = Blueprint("resume", __name__, url_prefix="/api/resume")

@resume_bp.route("/academic-profile", methods=["GET"])
def get_academic_profile():
    """
    Returns authentic academic records and CGPA for the authenticated student.
    Zero fabricated data; acts as single source of truth for resume education details.
    """
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    profile, err = resume_service.get_academic_profile(student.id)
    if err:
        return jsonify({"success": False, "error": err}), 400
    return jsonify({"success": True, "data": profile, "profile": profile})

@resume_bp.route("/default", methods=["GET"])
def get_default_resume():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    resume = resume_service.get_or_create_default_resume(student.id)
    return jsonify({"success": True, "data": resume.to_dict(), "resume": resume.to_dict()})

@resume_bp.route("", methods=["GET"])
def list_resumes():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    resumes = resume_service.list_resumes(student.id)
    return jsonify({"success": True, "count": len(resumes), "resumes": resumes, "data": resumes})

@resume_bp.route("/create", methods=["POST"])
def create_resume():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = request.get_json() or {}
    resume = resume_service.create_resume(student.id, data)
    return jsonify({"success": True, "resume_id": resume.id, "resume": resume.to_dict(), "data": resume.to_dict()})

@resume_bp.route("/upload", methods=["POST"])
def upload_resume():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    if "file" not in request.files and "resume_file" not in request.files:
        return jsonify({"success": False, "error": "No file uploaded"}), 400

    file = request.files.get("file") or request.files.get("resume_file")
    target_dir = os.path.join(Config.BASE_DIR, "backend", "uploads", "resumes")
    result, err = resume_service.upload_and_analyze(student.id, file, target_dir)
    if err:
        return jsonify({"success": False, "error": err}), 400

    return jsonify({"success": True, "message": "Resume uploaded and analyzed successfully", "data": result})

@resume_bp.route("/<int:resume_id>", methods=["GET"])
def get_resume(resume_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    resume = resume_service.get_resume(resume_id, student.id)
    if not resume:
        return jsonify({"success": False, "error": "Resume not found"}), 404
    return jsonify({"success": True, "data": resume.to_dict()})

@resume_bp.route("/<int:resume_id>", methods=["PUT"])
def update_resume(resume_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = request.get_json() or {}
    resume, err = resume_service.update_resume(resume_id, student.id, data)
    if err:
        return jsonify({"success": False, "error": err}), 400
    return jsonify({"success": True, "data": resume.to_dict()})

@resume_bp.route("/<int:resume_id>", methods=["DELETE"])
def delete_resume(resume_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    ok, msg = resume_service.delete_resume(resume_id, student.id)
    if not ok:
        return jsonify({"success": False, "error": msg}), 400
    return jsonify({"success": True, "message": msg})

# ==============================================================================
# AI Resume Optimization Endpoints (Dedicated Resume Gemini Service)
# ==============================================================================

@resume_bp.route("/ai/enhance", methods=["POST"])
def ai_enhance():
    """
    Enhances an individual resume section (summary, project bullet, experience, skills, achievement).
    Never invents facts, fake companies, or fabricated metrics.
    """
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    payload = request.get_json() or {}
    section_type = payload.get("section_type", "summary")
    text = (payload.get("text") or payload.get("original_text") or payload.get("content") or "").strip()
    target_role = payload.get("target_role") or "Software Engineer"

    if not text:
        return jsonify({"success": False, "error": "Please provide section text to enhance."}), 400

    acad_profile, _ = resume_service.get_academic_profile(student.id)

    student_context = {
        "degree": acad_profile.get("degree") if acad_profile else "B.Tech Computer Science",
        "cgpa": acad_profile.get("cumulative_cgpa") if acad_profile else "",
        "target_role": target_role
    }

    result = resume_ai_service.enhance_section(
        section_type=section_type,
        original_text=text,
        student_context=student_context,
        target_role=target_role
    )
    return jsonify(result)

@resume_bp.route("/ai/curate", methods=["POST"])
def ai_curate():
    """
    Executes complete 4-step AI resume optimization:
    Step 1: Analyzing Resume
    Step 2: Optimizing Content
    Step 3: ATS Review
    Step 4: Final Review with individual actionable suggestions
    """
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    payload = request.get_json() or {}
    resume_data = payload.get("resume_data") or {}
    target_role = payload.get("target_role") or resume_data.get("target_role") or "Software Engineer"

    acad_profile, _ = resume_service.get_academic_profile(student.id)

    result = resume_ai_service.curate_full_resume(
        resume_data=resume_data,
        student_academic_info=acad_profile,
        target_role=target_role
    )
    return jsonify(result)

@resume_bp.route("/ai/analyze", methods=["POST"])
def ai_analyze_resume():
    """
    Deep ATS analysis and role keyword matching using dedicated Resume Gemini engine.
    """
    payload = request.get_json() or {}
    resume_data = payload.get("resume_data") or {}
    job_description = payload.get("job_description")
    target_role = payload.get("target_role")

    result = resume_ai_service.analyze_resume_ats(
        resume_data=resume_data,
        job_description=job_description,
        target_role=target_role
    )
    return jsonify(result)

@resume_bp.route("/ai/regenerate-section", methods=["POST"])
def ai_regenerate_section():
    """
    Regenerates a specific section with alternative tone or emphasis (technical, concise, leadership).
    """
    payload = request.get_json() or {}
    section_type = payload.get("section_type", "summary")
    original_text = payload.get("original_text", "").strip()
    style_variant = payload.get("style_variant", "technical")
    target_role = payload.get("target_role", "Software Engineer")

    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    acad_profile, _ = resume_service.get_academic_profile(student.id)

    student_context = {
        "degree": acad_profile.get("degree") if acad_profile else "B.Tech Computer Science",
        "cgpa": acad_profile.get("cumulative_cgpa") if acad_profile else "",
        "target_role": target_role,
        "style_variant": style_variant
    }

    result = resume_ai_service.enhance_section(
        section_type=section_type,
        original_text=original_text,
        student_context=student_context,
        target_role=target_role
    )
    return jsonify(result)

# ==============================================================================
# PDF Export Endpoints
# ==============================================================================

@resume_bp.route("/export/pdf", methods=["POST"])
def export_pdf_post():
    """
    Generates a professional, selectable-text A4 PDF of the resume matching
    the selected template (modern, minimal, technical).
    """
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    payload = request.get_json() or {}
    resume_data = payload.get("resume_data") or payload
    template = payload.get("template") or resume_data.get("template") or "modern"

    try:
        buffer, filename = resume_service.export_pdf(student.id, resume_data, template=template)
        return send_file(
            buffer,
            mimetype="application/pdf",
            as_attachment=True,
            download_name=filename
        )
    except Exception as e:
        print(f"Error generating PDF: {e}")
        return jsonify({"success": False, "error": f"Failed to generate PDF: {str(e)}"}), 500

@resume_bp.route("/<int:resume_id>/export-pdf", methods=["GET"])
def export_pdf_by_id(resume_id):
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    resume = resume_service.get_resume(resume_id, student.id)
    if not resume:
        return jsonify({"success": False, "error": "Resume not found"}), 404

    template = request.args.get("template") or resume.template or "modern"
    buffer, filename = resume_service.export_pdf(student.id, resume.to_dict(), template=template)
    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename
    )
