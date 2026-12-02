import os
import tempfile
import unittest
from unittest.mock import patch

from backend.app import create_app
from backend.config import Config
from backend.database.db import db


class GradeWise20IsolatedTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db_fd, cls.db_path = tempfile.mkstemp(prefix="gradewise_test_", suffix=".db")

        class IsolatedTestConfig(Config):
            TESTING = True
            WTF_CSRF_ENABLED = False
            SQLALCHEMY_DATABASE_URI = f"sqlite:///{cls.db_path}"

        cls.app = create_app(IsolatedTestConfig)
        with cls.app.app_context():
            db.create_all()

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.session.remove()
            db.drop_all()
        os.close(cls.db_fd)
        if os.path.exists(cls.db_path):
            os.unlink(cls.db_path)

    def test_01_public_and_protected_routes(self):
        client = self.app.test_client()
        # Unauthenticated "/" serves landing.html
        res = client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Your Academic Journey, Smarter.", res.data)

        # Protected HTML routes redirect to login.html
        for page in ["/index.html", "/sem1.html", "/copilot.html", "/timetable.html"]:
            r = client.get(page)
            self.assertEqual(r.status_code, 302, page)
            self.assertIn("/login.html", r.location)

        # Protected API routes return 401
        self.assertEqual(client.get("/api/academic/profile").status_code, 401)
        self.assertEqual(client.get("/api/academic/cgpa").status_code, 401)
        self.assertEqual(client.post("/api/voice/query", json={"message": "hi"}).status_code, 401)

    def test_02_registration_duplicate_login_logout(self):
        client = self.app.test_client()
        # Password mismatch
        r = client.post("/api/auth/register", json={
            "full_name": "Alice Tester",
            "email": "alice@test.edu",
            "password": "Password123!",
            "confirm_password": "WrongPassword",
        })
        self.assertEqual(r.status_code, 400)

        # Valid registration
        r = client.post("/api/auth/register", json={
            "full_name": "Alice Tester",
            "email": "alice@test.edu",
            "password": "Password123!",
            "confirm_password": "Password123!",
        })
        self.assertEqual(r.status_code, 201)
        self.assertTrue(r.get_json()["success"])

        # Duplicate email prevented
        r_dup = client.post("/api/auth/register", json={
            "full_name": "Alice Clone",
            "email": "ALICE@test.edu",
            "password": "Password123!",
            "confirm_password": "Password123!",
        })
        self.assertEqual(r_dup.status_code, 409)

        # Session persisted on /api/auth/me and "/" serves index.html
        me = client.get("/api/auth/me").get_json()
        self.assertTrue(me["authenticated"])
        self.assertEqual(me["user"]["email"], "alice@test.edu")
        self.assertEqual(client.get("/").status_code, 200)

        # Logout clears session
        client.post("/api/auth/logout")
        me_after = client.get("/api/auth/me").get_json()
        self.assertFalse(me_after["authenticated"])

        # Wrong password login fails
        bad_login = client.post("/api/auth/login", json={
            "email": "alice@test.edu",
            "password": "WrongPassword",
        })
        self.assertEqual(bad_login.status_code, 401)

        # Valid login succeeds
        good_login = client.post("/api/auth/login", json={
            "email": "alice@test.edu",
            "password": "Password123!",
        })
        self.assertEqual(good_login.status_code, 200)

    def test_03_academic_crud_cgpa_and_reset(self):
        client = self.app.test_client()
        client.post("/api/auth/login", json={"email": "alice@test.edu", "password": "Password123!"})

        # Sync Semester 1
        r1 = client.put("/api/academic/semester/1", json={
            "track_or_cycle": "ece",
            "subjects": [
                {"code": "MTH165", "name": "Maths", "credits": 4, "max_marks": 100, "components": {"m": 92}},
                {"code": "CSE111", "name": "Orientation", "credits": 2, "max_marks": 100, "components": {"m": 85}},
            ],
        })
        self.assertEqual(r1.status_code, 200)
        d1 = r1.get_json()
        # 92 -> O (10), 85 -> A+ (9): (4*10 + 2*9)/6 = 58/6 = 9.67
        self.assertEqual(d1["data"]["sgpa"], 9.67)
        self.assertEqual(d1["current_cgpa"], 9.67)

        # Add single subject in Semester 2 via POST /api/academic/subjects
        r2 = client.post("/api/academic/subjects", json={
            "semester_number": 2,
            "code": "CSE205",
            "name": "DSA",
            "credits": 4,
            "max_marks": 100,
            "marks": 75,  # A -> 8.0
        })
        self.assertEqual(r2.status_code, 201)

        # Verify summary & cgpa: (9.67*6 + 8.0*4)/10 = 9.00
        cgpa_res = client.get("/api/academic/cgpa").get_json()
        self.assertEqual(cgpa_res["completed_credits"], 10.0)
        self.assertEqual(cgpa_res["current_cgpa"], 9.0)

        # Verify dedicated AcademicPerformance row persisted in DB
        with self.app.app_context():
            from backend.models.academic import AcademicPerformance
            from backend.models.student import Student
            alice = Student.query.filter_by(email="alice@test.edu").first()
            perf = AcademicPerformance.query.filter_by(student_id=alice.id).first()
            self.assertIsNotNone(perf)
            self.assertEqual(perf.current_cgpa, 9.0)
            self.assertEqual(perf.completed_credits, 10.0)
            self.assertEqual(perf.sem1_sgpa, 9.67)
            self.assertEqual(perf.sem2_sgpa, 8.0)

        # Reset Semester 2 persists to DB & updates AcademicPerformance
        del_res = client.delete("/api/academic/semester/2")
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(del_res.get_json()["current_cgpa"], 9.67)

    def test_04_local_migration_and_reconciliation(self):
        client = self.app.test_client()
        client.post("/api/auth/login", json={"email": "alice@test.edu", "password": "Password123!"})

        # Sem 1 already exists on server -> must be skipped, while Sem 3 is imported
        res = client.post("/api/auth/migrate-local", json={
            "semesters": {
                "1": {
                    "track_or_cycle": "ece",
                    "subjects": [{"code": "MTH165", "name": "Maths", "credits": 4, "max_marks": 100, "components": {"m": 40}}],
                },
                "3": {
                    "track_or_cycle": "aiml",
                    "subjects": [{"code": "INT335", "name": "ML", "credits": 4, "max_marks": 100, "components": {"m": 82}}],
                },
            }
        })
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertEqual(data["skipped_semesters"], [1])
        self.assertEqual(data["imported_semesters"], [3])

    def test_05_multi_user_isolation_and_voice(self):
        client_b = self.app.test_client()
        reg_b = client_b.post("/api/auth/register", json={
            "full_name": "Bob Student",
            "email": "bob@test.edu",
            "password": "Password123!",
            "confirm_password": "Password123!",
        })
        self.assertEqual(reg_b.status_code, 201)

        # Bob has zero semesters of his own
        sems_b = client_b.get("/api/academic/semesters").get_json()
        self.assertEqual(sems_b["count"], 0)

        # Bob cannot access Alice's student_id=1 via query param
        forbidden = client_b.get("/api/academic/profile?student_id=1")
        self.assertEqual(forbidden.status_code, 403)
        self.assertEqual(forbidden.get_json()["code"], "FORBIDDEN_CROSS_USER")

        # Voice uses authenticated Bob's context (and handles offline Gemini cleanly)
        with patch("backend.services.gemini_service.gemini_service._execute_with_retry", return_value=(None, "offline")):
            v_res = client_b.post("/api/voice/query", json={"message": "What if I get a 9 next semester?"})
            self.assertEqual(v_res.status_code, 200)
            self.assertIn("9.00", v_res.get_json()["display_text"])


if __name__ == "__main__":
    unittest.main()
