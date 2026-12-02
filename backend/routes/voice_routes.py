import logging
from flask import Blueprint, request, jsonify
from backend.config import Config
from backend.services.gemini_service import gemini_service
from backend.services.voice_transcription import voice_transcription_service, ALLOWED_AUDIO_MIME_TYPES
from backend.services.voice_service import voice_service
from backend.utils.auth_utils import require_authenticated_student

logger = logging.getLogger("GradeWise.VoiceRoutes")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

voice_bp = Blueprint("voice", __name__, url_prefix="/api/voice")


@voice_bp.route("/status", methods=["GET"])
def voice_status():
    return jsonify({
        "success": True,
        "feature": "GradeWise Voice",
        "gemini_configured": bool(gemini_service.api_key),
        "max_audio_bytes": Config.VOICE_MAX_AUDIO_BYTES,
        "rate_limit_per_min": Config.VOICE_RATE_LIMIT_PER_MIN,
        "allowed_mime_types": sorted(ALLOWED_AUDIO_MIME_TYPES),
    })


@voice_bp.route("/transcribe", methods=["POST"])
def transcribe_audio():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp

    if not voice_service.check_rate_limit(student.id):
        return jsonify({
            "success": False,
            "error": "Rate limit reached. Please wait before sending more audio.",
            "code": "rate_limited",
        }), 429

    if "audio" not in request.files:
        return jsonify({
            "success": False,
            "error": "No audio file provided in 'audio' field.",
            "code": "missing_audio",
        }), 400

    audio_file = request.files["audio"]
    mime_type = audio_file.mimetype or request.form.get("mime_type", "")
    audio_bytes = audio_file.read()

    result = voice_transcription_service.transcribe_audio(audio_bytes, mime_type)
    if not result.get("success"):
        code = result.get("code", "error")
        status = 400 if code == "invalid_audio" else (429 if code == "rate_limited" else 503)
        return jsonify(result), status

    return jsonify(result)


@voice_bp.route("/query", methods=["POST"])
def voice_query():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp

    try:
        payload = request.get_json(silent=True) or {}
        user_message = payload.get("message", "")
        session_history = payload.get("session_history")

        result = voice_service.process_voice_query(
            user_message,
            session_history=session_history,
            student=student,
        )
        if not result.get("success"):
            status = result.pop("status_code", 400)
            return jsonify(result), status

        return jsonify(result)
    except Exception as exc:
        logger.exception("Unhandled error in /api/voice/query")
        return jsonify({
            "success": False,
            "error": f"Voice assistant encountered an error: {exc}",
        }), 500


@voice_bp.route("/confirm-action", methods=["POST"])
def confirm_action():
    student, err_resp = require_authenticated_student()
    if err_resp:
        return err_resp

    payload = request.get_json(silent=True) or {}
    action_id = (payload.get("action_id") or "").strip()
    confirmed = bool(payload.get("confirmed", False))

    if not action_id:
        return jsonify({"success": False, "error": "Missing action_id."}), 400

    result = voice_service.execute_confirmed_action(action_id, confirmed, student=student)
    if not result.get("success"):
        status = result.pop("status_code", 400)
        return jsonify(result), status

    return jsonify(result)
