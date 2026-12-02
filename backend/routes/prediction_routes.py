from flask import Blueprint, request, jsonify
from backend.utils.auth_utils import require_authenticated_student
from backend.services.academic_service import academic_service
from backend.models.academic import SemesterRecord
from backend.ml.predict_sgpa import predictor
from backend.ml.model_evaluation import get_ml_system_status

prediction_bp = Blueprint("prediction", __name__, url_prefix="/api/prediction")

@prediction_bp.route("/sgpa", methods=["GET"])
def predict_sgpa():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp
    semesters = SemesterRecord.query.filter_by(student_id=student.id).all()
    
    target_credits = float(request.args.get("credits", 24.0))
    result = predictor.predict(student, semesters, target_credits=target_credits)
    
    return jsonify({
        "success": True,
        "prediction_data": result
    })

@prediction_bp.route("/ml-status", methods=["GET"])
def ml_status():
    status = get_ml_system_status()
    return jsonify({
        "success": True,
        "ml_system": status
    })

