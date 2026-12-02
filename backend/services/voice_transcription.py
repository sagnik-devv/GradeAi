import logging
from typing import Dict, Any, Tuple
from google.genai import types
from backend.config import Config
from backend.services.gemini_service import gemini_service

logger = logging.getLogger("GradeWise.VoiceTranscription")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

ALLOWED_AUDIO_MIME_TYPES = {
    "audio/webm",
    "audio/ogg",
    "audio/mp4",
    "audio/mpeg",
    "audio/mp3",
    "audio/wav",
    "audio/x-wav",
    "audio/flac",
    "audio/aac",
}


class VoiceTranscriptionService:
    """
    Validates and transcribes uploaded audio bytes on the backend via Google Gemini
    without storing raw audio files or logging transcript contents.
    """

    @staticmethod
    def normalize_mime_type(raw_mime: str) -> str:
        if not raw_mime:
            return ""
        return raw_mime.split(";")[0].strip().lower()

    def validate_audio(self, audio_bytes: bytes, mime_type: str) -> Tuple[bool, str]:
        if not audio_bytes:
            return False, "No audio data received."

        max_bytes = Config.VOICE_MAX_AUDIO_BYTES
        if len(audio_bytes) > max_bytes:
            mb = round(max_bytes / (1024 * 1024), 1)
            return False, f"Audio file exceeds the {mb} MB limit."

        normalized = self.normalize_mime_type(mime_type)
        if normalized not in ALLOWED_AUDIO_MIME_TYPES:
            return False, f"Unsupported audio format '{normalized or 'unknown'}'."

        return True, ""

    def transcribe_audio(self, audio_bytes: bytes, mime_type: str) -> Dict[str, Any]:
        normalized_mime = self.normalize_mime_type(mime_type)
        valid, err_msg = self.validate_audio(audio_bytes, normalized_mime)
        if not valid:
            return {"success": False, "error": err_msg, "code": "invalid_audio"}

        if not gemini_service.api_key or not gemini_service.client:
            gemini_service._init_client()
        if not gemini_service.client:
            return {
                "success": False,
                "error": "Gemini API key is not configured for audio transcription.",
                "code": "missing_api_key",
            }

        audio_part = types.Part.from_bytes(data=audio_bytes, mime_type=normalized_mime)
        prompt = (
            "Transcribe the spoken user audio accurately into plain English text. "
            "Return ONLY the exact transcribed words with punctuation. "
            "If the audio is silent or unintelligible, return an empty string."
        )

        models = []
        if Config.GEMINI_MODEL:
            models.append(Config.GEMINI_MODEL)
        for m in gemini_service.VALID_MODELS:
            if m not in models:
                models.append(m)

        last_err = "Transcription failed."
        for model_name in models:
            try:
                response = gemini_service.client.models.generate_content(
                    model=model_name,
                    contents=[prompt, audio_part],
                )
                transcript = (response.text or "").strip() if response else ""
                logger.info("Voice audio transcribed via %s (%d bytes).", model_name, len(audio_bytes))
                return {
                    "success": True,
                    "transcript": transcript,
                    "model_used": model_name,
                    "source": "gemini-audio",
                }
            except Exception as e:
                err_str = str(e)
                last_err = f"{type(e).__name__}"
                logger.warning("Audio transcription failed on %s: %s", model_name, type(e).__name__)
                if "401" in err_str or "403" in err_str or "API_KEY_INVALID" in err_str:
                    return {
                        "success": False,
                        "error": "Gemini authentication failed (invalid API key).",
                        "code": "auth_error",
                    }
                if "429" in err_str:
                    return {
                        "success": False,
                        "error": "Voice transcription rate-limited by Gemini. Please try again shortly.",
                        "code": "rate_limited",
                    }
                continue

        return {
            "success": False,
            "error": f"Audio transcription unavailable ({last_err}). Please type your message or use Chrome/Edge speech recognition.",
            "code": "transcription_unavailable",
        }


voice_transcription_service = VoiceTranscriptionService()
