import io
import unittest
from unittest.mock import patch

from backend.app import create_app
from backend.config import Config
from backend.services.voice_response import voice_response_formatter
from backend.services.voice_transcription import voice_transcription_service
from backend.services.voice_service import voice_service


class GradeWiseVoiceTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(Config)
        cls.app.config["TESTING"] = True
        cls.client = cls.app.test_client()
        with cls.app.app_context():
            from backend.services.academic_service import academic_service
            student = academic_service.get_or_create_default_student()
            with cls.client.session_transaction() as sess:
                sess["user_id"] = student.id

    def setUp(self):
        # Reset in-memory rate limit buckets between tests
        voice_service._rate_buckets.clear()

    def test_voice_status_endpoint(self):
        res = self.client.get("/api/voice/status")
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["feature"], "GradeWise Voice")
        self.assertIn("audio/webm", data["allowed_mime_types"])

    def test_transcribe_validation_errors(self):
        # Missing audio field
        res = self.client.post("/api/voice/transcribe")
        self.assertEqual(res.status_code, 400)

        # Unsupported mime type
        res = self.client.post(
            "/api/voice/transcribe",
            data={"audio": (io.BytesIO(b"1234"), "test.exe"), "mime_type": "application/x-msdownload"},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(res.get_json()["code"], "invalid_audio")

        # Oversized audio (>8MB)
        oversized = b"a" * (Config.VOICE_MAX_AUDIO_BYTES + 10)
        res = self.client.post(
            "/api/voice/transcribe",
            data={"audio": (io.BytesIO(oversized), "voice.webm"), "mime_type": "audio/webm"},
            content_type="multipart/form-data",
        )
        self.assertEqual(res.status_code, 400)

    def test_transcribe_missing_api_key_graceful(self):
        with patch("backend.services.gemini_service.gemini_service.api_key", ""), \
             patch("backend.services.gemini_service.gemini_service.client", None), \
             patch("backend.services.gemini_service.gemini_service._init_client"):
            res = voice_transcription_service.transcribe_audio(b"valid-bytes", "audio/webm")
            self.assertFalse(res["success"])
            self.assertEqual(res["code"], "missing_api_key")

    def test_spoken_text_formatting(self):
        md = "## Your CGPA\n- Current CGPA: **8.15**\n```python\nprint('hi')\n```\nSee [Dashboard](index.html)."
        spoken = voice_response_formatter.to_spoken_text(md)
        self.assertNotIn("**", spoken)
        self.assertNotIn("##", spoken)
        self.assertNotIn("```", spoken)
        self.assertIn("8.15", spoken)
        self.assertIn("Dashboard", spoken)

    def test_navigation_and_confirmable_actions(self):
        nav_cases = [
            ("Open my CGPA calculator", "index.html"),
            ("Take me to the timetable", "timetable.html"),
            ("Show my placement eligibility", "career/eligibility.html"),
            ("Open my saved applications", "career/applications.html"),
        ]
        for query, expected_path in nav_cases:
            action = voice_response_formatter.detect_predefined_action(query)
            self.assertIsNotNone(action, query)
            self.assertEqual(action["type"], "navigate")
            self.assertFalse(action["requires_confirmation"])
            self.assertEqual(action["path"], expected_path)

        for query in [
            "Generate my academic report",
            "Create a study schedule for tomorrow",
            "Rebalance my missed timetable sessions",
        ]:
            action = voice_response_formatter.detect_predefined_action(query)
            self.assertIsNotNone(action, query)
            self.assertEqual(action["type"], "confirmable")
            self.assertTrue(action["requires_confirmation"])

    def test_voice_query_validation_and_navigation(self):
        # Empty query
        res = self.client.post("/api/voice/query", json={"message": "   "})
        self.assertEqual(res.status_code, 400)

        # Too long
        res = self.client.post("/api/voice/query", json={"message": "x" * 1600})
        self.assertEqual(res.status_code, 400)

        # Navigation command executes immediately without needing Gemini
        res = self.client.post("/api/voice/query", json={"message": "Take me to the timetable"})
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["success"])
        self.assertEqual(data["action"]["path"], "timetable.html")

    def test_followup_domain_and_projection_fallback(self):
        # Follow-up question "What if I get a 9 next semester?" after CGPA context
        history = [
            {"role": "user", "content": "What is my CGPA?"},
            {"role": "assistant", "content": "Your current CGPA is 7.50."},
        ]
        domains = voice_service.classify_domains("What if I get a 9 next semester?", history)
        self.assertIn("academic", domains)

        with patch("backend.services.gemini_service.gemini_service._execute_with_retry", return_value=(None, "offline")):
            res = self.client.post("/api/voice/query", json={
                "message": "What if I get a 9 next semester?",
                "session_history": history,
            })
            self.assertEqual(res.status_code, 200)
            data = res.get_json()
            self.assertTrue(data["success"])
            self.assertIn("9.00", data["display_text"])

    def test_voice_rate_limit(self):
        with patch.object(Config, "VOICE_RATE_LIMIT_PER_MIN", 2):
            self.client.post("/api/voice/query", json={"message": "Open my timetable"})
            self.client.post("/api/voice/query", json={"message": "Open my timetable"})
            res3 = self.client.post("/api/voice/query", json={"message": "Open my timetable"})
            self.assertEqual(res3.status_code, 429)

    def test_confirm_action_endpoint(self):
        res = self.client.post("/api/voice/confirm-action", json={"action_id": "generate_academic_report", "confirmed": False})
        self.assertEqual(res.status_code, 400)

        res = self.client.post("/api/voice/confirm-action", json={"action_id": "generate_academic_report", "confirmed": True})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["navigate_to"], "copilot.html?action=download_report")

    def test_existing_endpoints_preserved(self):
        self.assertEqual(self.client.get("/api/health").status_code, 200)
        self.assertEqual(self.client.get("/api/copilot/tokens").status_code, 200)
        self.assertEqual(self.client.get("/api/resume/academic-profile").status_code, 200)


if __name__ == "__main__":
    unittest.main()
