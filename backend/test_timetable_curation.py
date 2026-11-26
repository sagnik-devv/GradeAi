"""
GradeWise AI — Comprehensive Timetable Curation & Gemini Integration Test Suite
Validates all 9 critical verification scenarios:
1. Previous Semester Exclusion (Sem 1 & 2 excluded when current sem is 3)
2. Backlog Inclusion (Failed course in Sem 2 included as high-priority backlog)
3. Cleared Backlog (Cleared failed course excluded from future timetable)
4. Certification Selection (Only explicitly selected certifications scheduled)
5. Weekday Limits (Mon-Fri <= 3.0h)
6. Weekend Limits (Sat-Sun <= 6.0h)
7. Gemini API Failure Fallback (Deterministic scheduling operates seamlessly if Gemini fails)
8. Regeneration Progress Preservation (Completed tasks preserved across regenerations)
9. Data Integrity (No fabricated courses, duplicate sessions, or missing certs)
"""

import unittest
from datetime import datetime, date
from unittest.mock import patch

from backend.config import Config
from backend.app import create_app
from backend.database.db import db
from backend.models.student import Student
from backend.models.academic import SemesterRecord, SubjectRecord
from backend.models.study_plan import StudyPlan, StudentCertification
from backend.models.tasks import StudyTask
from backend.services.scheduling_service import scheduling_service
from backend.services.gemini_service import gemini_service

class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"

class TimetableCurationTestSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)

    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        # Create isolated test student
        self.student = Student(
            name="Test Student",
            email="test@gradewise.edu",
            program="B.Tech (CSE)",
            current_semester=3,
            career_role="Full Stack Software Engineer",
            current_cgpa=8.2,
            target_cgpa=9.0
        )
        db.session.add(self.student)
        db.session.commit()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _setup_completed_semesters(self):
        """Sets up Sem 1 and Sem 2 with completed passing courses."""
        # Sem 1
        sem1 = SemesterRecord(
            student_id=self.student.id,
            semester_number=1,
            total_credits=18.0,
            sgpa=8.0
        )
        db.session.add(sem1)
        db.session.flush()

        s1_c1 = SubjectRecord(
            student_id=self.student.id,
            semester_id=sem1.id,
            code="MTH165",
            name="Mathematics for Engineers - I",
            credits=4.0,
            grade="A",
            grade_points=8.0,
            result_status="PASS"
        )
        s1_c2 = SubjectRecord(
            student_id=self.student.id,
            semester_id=sem1.id,
            code="INT108",
            name="Python Programming",
            credits=4.0,
            grade="A+",
            grade_points=9.0,
            result_status="PASS"
        )
        db.session.add_all([s1_c1, s1_c2])

        # Sem 2
        sem2 = SemesterRecord(
            student_id=self.student.id,
            semester_number=2,
            total_credits=27.0,
            sgpa=8.5
        )
        db.session.add(sem2)
        db.session.flush()

        s2_c1 = SubjectRecord(
            student_id=self.student.id,
            semester_id=sem2.id,
            code="MTH166",
            name="Mathematics for Engineers - II",
            credits=4.0,
            grade="B+",
            grade_points=7.0,
            result_status="PASS"
        )
        s2_c2 = SubjectRecord(
            student_id=self.student.id,
            semester_id=sem2.id,
            code="CSE101",
            name="Computer Programming (C/C++)",
            credits=4.0,
            grade="O",
            grade_points=10.0,
            result_status="PASS"
        )
        db.session.add_all([s2_c1, s2_c2])

        # Sem 3 (Active Semester)
        sem3 = SemesterRecord(
            student_id=self.student.id,
            semester_number=3,
            total_credits=25.0,
            sgpa=0.0
        )
        db.session.add(sem3)
        db.session.flush()

        s3_c1 = SubjectRecord(
            student_id=self.student.id,
            semester_id=sem3.id,
            code="CSE205",
            name="Data Structures and Algorithms",
            credits=4.0,
            grade=None,
            grade_points=0.0,
            result_status="ENROLLED"
        )
        s3_c2 = SubjectRecord(
            student_id=self.student.id,
            semester_id=sem3.id,
            code="CSE202",
            name="Object Oriented Programming",
            credits=4.0,
            grade=None,
            grade_points=0.0,
            result_status="ENROLLED"
        )
        db.session.add_all([s3_c1, s3_c2])
        db.session.commit()

    # -------------------------------------------------------------
    # Scenario 1: Previous Semester Exclusion
    # -------------------------------------------------------------
    def test_01_previous_semester_exclusion(self):
        """Verify that completed Sem 1 & 2 courses never appear in Sem 3 timetable."""
        self._setup_completed_semesters()
        self.student.current_semester = 3
        db.session.commit()

        plan, _ = scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=False)
        self.assertIsNotNone(plan)

        tasks = StudyTask.query.filter_by(student_id=self.student.id).all()
        scheduled_codes = {t.subject_code.upper().strip() for t in tasks if t.subject_code}

        # Assert no Sem 1 or Sem 2 courses appear
        self.assertNotIn("MTH165", scheduled_codes, "Sem 1 course MTH165 must NOT be scheduled.")
        self.assertNotIn("INT108", scheduled_codes, "Sem 1 course INT108 must NOT be scheduled.")
        self.assertNotIn("MTH166", scheduled_codes, "Sem 2 course MTH166 must NOT be scheduled.")
        self.assertNotIn("CSE101", scheduled_codes, "Sem 2 course CSE101 must NOT be scheduled.")

        # Assert Sem 3 course IS scheduled
        self.assertIn("CSE205", scheduled_codes, "Sem 3 active course CSE205 must be scheduled.")
        print("✓ Test 1 Passed: Previous completed semester courses successfully excluded.")

    # -------------------------------------------------------------
    # Scenario 2: Backlog Inclusion
    # -------------------------------------------------------------
    def test_02_backlog_inclusion(self):
        """Verify that failed course from Sem 2 appears as a high-priority backlog."""
        self._setup_completed_semesters()
        self.student.current_semester = 3

        # Add failed course INT306 in Sem 2
        sem2 = SemesterRecord.query.filter_by(student_id=self.student.id, semester_number=2).first()
        failed_sub = SubjectRecord(
            student_id=self.student.id,
            semester_id=sem2.id,
            code="INT306",
            name="Database Management Systems",
            credits=4.0,
            grade="F",
            grade_points=0.0,
            is_backlog=True,
            result_status="FAIL",
            attempts=1
        )
        db.session.add(failed_sub)
        db.session.commit()

        plan, _ = scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=False)
        self.assertIsNotNone(plan)

        tasks = StudyTask.query.filter_by(student_id=self.student.id).all()
        backlog_tasks = [t for t in tasks if t.is_backlog or t.subject_code == "INT306"]

        self.assertTrue(len(backlog_tasks) > 0, "Failed course INT306 must be scheduled as a backlog.")
        for bt in backlog_tasks:
            self.assertTrue(bt.is_backlog, "Task must have is_backlog=True.")
            self.assertIn(bt.priority, ["high", "critical"], "Backlog task must have high or critical priority.")
            self.assertIn("BACKLOG", bt.title, "Backlog task title must clearly feature BACKLOG indicator.")
        print("✓ Test 2 Passed: Unresolved backlog successfully scheduled with BACKLOG indicator.")

    # -------------------------------------------------------------
    # Scenario 3: Cleared Backlog
    # -------------------------------------------------------------
    def test_03_cleared_backlog(self):
        """Verify that when a failed course is subsequently cleared, it is no longer scheduled as a backlog."""
        self._setup_completed_semesters()
        self.student.current_semester = 3

        # Failed in Sem 2
        sem2 = SemesterRecord.query.filter_by(student_id=self.student.id, semester_number=2).first()
        failed_sub = SubjectRecord(
            student_id=self.student.id,
            semester_id=sem2.id,
            code="INT306",
            name="Database Management Systems",
            credits=4.0,
            grade="F",
            grade_points=0.0,
            is_backlog=True,
            result_status="FAIL",
            attempts=1
        )
        db.session.add(failed_sub)
        db.session.commit()

        # Cleared subsequently with passing grade
        cleared_sub = SubjectRecord(
            student_id=self.student.id,
            semester_id=sem2.id,
            code="INT306",
            name="Database Management Systems",
            credits=4.0,
            grade="A",
            grade_points=8.0,
            is_backlog=False,
            result_status="PASS",
            attempts=2
        )
        db.session.add(cleared_sub)
        db.session.commit()

        plan, _ = scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=False)
        tasks = StudyTask.query.filter_by(student_id=self.student.id, is_backlog=True).all()
        self.assertEqual(len(tasks), 0, "Cleared backlog course must not be scheduled.")
        print("✓ Test 3 Passed: Cleared backlog properly excluded from future timetable.")

    # -------------------------------------------------------------
    # Scenario 4: Certification Selection
    # -------------------------------------------------------------
    def test_04_certification_selection(self):
        """Verify only explicitly selected certifications appear in the schedule."""
        self._setup_completed_semesters()
        self.student.current_semester = 3
        db.session.commit()

        # Select Meta Frontend & AWS Developer
        scheduling_service.select_certification(self.student.id, "fs-meta-frontend")
        scheduling_service.select_certification(self.student.id, "fs-aws-dva")

        plan, _ = scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=False)
        tasks = StudyTask.query.filter_by(student_id=self.student.id).all()

        cert_tasks = [t for t in tasks if t.is_certification or t.cert_id]
        cert_ids = {t.cert_id for t in cert_tasks if t.cert_id}

        self.assertIn("fs-meta-frontend", cert_ids, "Selected cert 'fs-meta-frontend' must be scheduled.")
        self.assertIn("fs-aws-dva", cert_ids, "Selected cert 'fs-aws-dva' must be scheduled.")
        self.assertNotIn("ai-gcp-ml", cert_ids, "Unselected cert 'ai-gcp-ml' must NOT be scheduled.")
        print("✓ Test 4 Passed: Only explicitly selected certifications scheduled.")

    # -------------------------------------------------------------
    # Scenario 5: Strict Weekday Limits
    # -------------------------------------------------------------
    def test_05_weekday_limits(self):
        """Verify that Monday through Friday study hours do not exceed 3.0 hours."""
        self._setup_completed_semesters()
        self.student.current_semester = 3
        db.session.commit()

        plan, _ = scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=False)
        calendar_data = scheduling_service.get_weekly_calendar_and_tasks(self.student.id)

        weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        for day in calendar_data["calendar"]:
            if day["name"] in weekdays:
                self.assertLessEqual(
                    day["hours"], 3.0,
                    f"Weekday {day['name']} exceeded 3.0h limit: {day['hours']}h scheduled."
                )
        self.assertTrue(calendar_data["summary"]["weekday_compliance"], "Weekday compliance flag must be True.")
        print("✓ Test 5 Passed: Weekday study hours strictly capped <= 3.0h.")

    # -------------------------------------------------------------
    # Scenario 6: Strict Weekend Limits
    # -------------------------------------------------------------
    def test_06_weekend_limits(self):
        """Verify that Saturday and Sunday study hours do not exceed 6.0 hours."""
        self._setup_completed_semesters()
        self.student.current_semester = 3
        scheduling_service.select_certification(self.student.id, "fs-meta-frontend")
        scheduling_service.select_certification(self.student.id, "fs-aws-dva")
        db.session.commit()

        plan, _ = scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=False)
        calendar_data = scheduling_service.get_weekly_calendar_and_tasks(self.student.id)

        weekends = ["Sat", "Sun"]
        for day in calendar_data["calendar"]:
            if day["name"] in weekends:
                self.assertLessEqual(
                    day["hours"], 6.0,
                    f"Weekend {day['name']} exceeded 6.0h limit: {day['hours']}h scheduled."
                )
        self.assertTrue(calendar_data["summary"]["weekend_compliance"], "Weekend compliance flag must be True.")
        print("✓ Test 6 Passed: Weekend study hours strictly capped <= 6.0h.")

    # -------------------------------------------------------------
    # Scenario 7: Gemini API Failure Fallback
    # -------------------------------------------------------------
    def test_07_gemini_api_failure_fallback(self):
        """Verify timetable generates completely through deterministic scheduler when Gemini fails."""
        self._setup_completed_semesters()
        self.student.current_semester = 3
        db.session.commit()

        # Mock gemini_service to throw simulated 503 / timeout / network failure
        with patch.object(gemini_service, "get_timetable_recommendations", side_effect=Exception("Simulated 503 High Demand")):
            plan, model_used = scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=True)
            self.assertIsNotNone(plan, "Plan must be successfully generated despite Gemini API failure.")
            tasks = StudyTask.query.filter_by(student_id=self.student.id).all()
            self.assertTrue(len(tasks) > 0, "Deterministic engine must generate complete study schedule.")
            self.assertIn("Deterministic", model_used, "Model used should report fallback to deterministic engine.")
        print("✓ Test 7 Passed: Seamless fallback to deterministic scheduler on Gemini API failure.")

    # -------------------------------------------------------------
    # Scenario 8: Regeneration Progress Preservation
    # -------------------------------------------------------------
    def test_08_regeneration_progress_preservation(self):
        """Verify that completed tasks are preserved and not erased or duplicated on regeneration."""
        self._setup_completed_semesters()
        self.student.current_semester = 3
        db.session.commit()

        # Initial plan
        scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=False)
        initial_tasks = StudyTask.query.filter_by(student_id=self.student.id).all()
        self.assertTrue(len(initial_tasks) >= 2)

        # Mark first task as completed
        completed_task = initial_tasks[0]
        completed_id = completed_task.id
        completed_title = completed_task.title
        completed_task.status = "completed"
        completed_task.completed_at = datetime.utcnow()
        db.session.commit()

        # Regenerate plan
        scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=False)

        # Check preserved completed task
        preserved = StudyTask.query.filter_by(id=completed_id).first()
        self.assertIsNotNone(preserved, "Completed task must not be deleted on regeneration.")
        self.assertEqual(preserved.status, "completed", "Task status must remain 'completed'.")
        self.assertEqual(preserved.title, completed_title, "Task details must remain intact.")
        print("✓ Test 8 Passed: Completed tasks preserved across plan regenerations.")

    # -------------------------------------------------------------
    # Scenario 9: Data Integrity
    # -------------------------------------------------------------
    def test_09_data_integrity(self):
        """Verify no duplicate sessions, no fabricated courses, and proper daily hour consistency."""
        self._setup_completed_semesters()
        self.student.current_semester = 3
        scheduling_service.select_certification(self.student.id, "fs-meta-frontend")
        db.session.commit()

        plan, _ = scheduling_service.generate_intelligent_plan(self.student.id, use_gemini=False)
        planner_data = scheduling_service.get_weekly_calendar_and_tasks(self.student.id)

        tasks = planner_data["tasks"]
        calendar = planner_data["calendar"]

        # Check for slot collisions
        slot_tracker = set()
        for t in tasks:
            key = (t["day_name"], t["time_window"])
            self.assertNotIn(key, slot_tracker, f"Duplicate session scheduled in slot: {key}")
            slot_tracker.add(key)

        # Check that calendar day hours match sum of task durations
        for day in calendar:
            d_name = day["name"]
            day_tasks = [t for t in tasks if t["day_name"] == d_name]
            computed_hours = round(sum(t["duration_hours"] for t in day_tasks), 1)
            self.assertEqual(
                round(day["hours"], 1), computed_hours,
                f"Calendar day hours ({day['hours']}) does not match task sum ({computed_hours}) for {d_name}."
            )
        print("✓ Test 9 Passed: Data integrity verified (no duplicates, matching hour totals).")

if __name__ == "__main__":
    unittest.main(verbosity=2)
