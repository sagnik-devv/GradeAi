from flask import Blueprint, jsonify
from backend.services.academic_service import academic_service
from backend.services.recommendation_service import recommendation_service
from backend.models.academic import SubjectRecord
from backend.ml.cluster_subjects import clusterer

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api/analytics")

@analytics_bp.route("/subject-clusters", methods=["GET"])
def get_subject_clusters():
    student = academic_service.get_or_create_default_student()
    subjects = SubjectRecord.query.filter_by(student_id=student.id).all()
    
    result = clusterer.analyze_subjects(subjects)
    return jsonify({
        "success": True,
        "clustering_data": result
    })

@analytics_bp.route("/insights", methods=["GET"])
def get_insights():
    student = academic_service.get_or_create_default_student()
    insights = recommendation_service.generate_academic_insights(student.id)
    return jsonify({
        "success": True,
        "count": len(insights),
        "insights": insights
    })

