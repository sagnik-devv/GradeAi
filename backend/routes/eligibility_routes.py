from flask import Blueprint, request, jsonify
from backend.utils.auth_utils import require_authenticated_student
from backend.services.academic_service import academic_service
from backend.services.eligibility_service import eligibility_service

eligibility_bp = Blueprint("eligibility", __name__, url_prefix="/api/eligibility")

@eligibility_bp.route("/companies", methods=["GET"])
def get_companies():
    companies = eligibility_service.list_companies()
    return jsonify({"success": True, "count": len(companies), "companies": companies, "data": companies})

@eligibility_bp.route("/company/<company_id>", methods=["GET"])
def get_company(company_id):
    company = eligibility_service.get_company(company_id)
    if not company:
        return jsonify({"success": False, "error": "Company not found"}), 404
    return jsonify({"success": True, "company": company, "data": company})

@eligibility_bp.route("/check", methods=["GET", "POST"])
def check_eligibility():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    data = eligibility_service.check_all_eligibility(student.id)
    
    # Create normalized evaluations list for frontend cards & comparison
    evaluations = []
    results = data.get("results", [])
    student_profile = data.get("student_profile", {})
    student_cgpa = student_profile.get("cgpa", 0.0)

    for r in results:
        roles = r.get("evaluated_roles", [])
        primary_role = roles[0] if roles else {}
        min_cgpa = primary_role.get("min_cgpa", 7.0)
        gap = primary_role.get("cgpa_gap", 0.0)
        
        evaluations.append({
            "company": {
                "id": r.get("id"),
                "name": r.get("name"),
                "tier": r.get("tier", "Dream"),
                "logo_url": r.get("logo", ""),
                "min_cgpa": min_cgpa,
                "package_ctc": primary_role.get("package_lpa", "Competitive"),
                "max_active_backlogs": primary_role.get("max_active_backlogs", 0),
                "industry": r.get("industry", "Technology"),
                "career_url": r.get("career_url", "")
            },
            "status": r.get("overall_status", "Not Eligible"),
            "role_name": primary_role.get("role_name", "Software Engineer"),
            "academic_gap": gap,
            "reasons": primary_role.get("reasons", []),
            "student_cgpa": student_cgpa,
            "cgpa_passed": primary_role.get("cgpa_passed", False),
            "matched_skills": primary_role.get("matched_skills", []),
            "missing_skills": primary_role.get("missing_skills", [])
        })

    return jsonify({
        "success": True,
        "evaluations": evaluations,
        "results": results,
        "student_cgpa": student_cgpa,
        "student_profile": student_profile,
        "total_companies": len(results),
        "data": data
    })

@eligibility_bp.route("/compare", methods=["GET", "POST"])
def compare_companies():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    req_data = request.get_json() if request.is_json else {}
    company_ids = req_data.get("company_ids") if req_data else None
    data = eligibility_service.compare_companies(student.id, company_ids=company_ids)
    matrix = data.get("comparison_matrix", [])
    return jsonify({
        "success": True,
        "comparison": matrix,
        "comparison_matrix": matrix,
        "data": data
    })
