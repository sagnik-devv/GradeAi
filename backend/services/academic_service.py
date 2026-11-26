import json
from backend.database.db import db
from backend.models.student import Student
from backend.models.academic import SemesterRecord, SubjectRecord
from backend.models.goals import AcademicGoal
from backend.models.tasks import StudyTask

class AcademicService:
    @staticmethod
    def get_or_create_default_student():
        student = Student.query.first()
        if not student:
            student = Student(
                name="GradeWise Student",
                email="student@gradewise.ai",
                program="B.Tech (CSE - AI and ML)",
                admission_year=2025,
                current_cgpa=0.0,
                target_cgpa=9.0
            )
            db.session.add(student)
            db.session.commit()
        return student

    @staticmethod
    def get_grade_points(percentage):
        if percentage >= 90:
            return "O", 10.0
        elif percentage >= 80:
            return "A+", 9.0
        elif percentage >= 70:
            return "A", 8.0
        elif percentage >= 60:
            return "B+", 7.0
        elif percentage >= 50:
            return "B", 6.0
        elif percentage >= 40:
            return "C", 5.0
        return "F", 0.0

    @classmethod
    def sync_semester_marks(cls, student_id, semester_num, track_or_cycle, subjects_data):
        """
        Syncs subjects and component marks for a semester into the database.
        subjects_data is a list of dicts:
        [{ "code": "MTH165", "name": "...", "credits": 4.0, "components": {"att": 4, "ca": 20, ...}, "attendance_pct": 85 }]
        """
        student = Student.query.get(student_id)
        if not student:
            return None, "Student not found"

        # Find or create SemesterRecord
        sem_record = SemesterRecord.query.filter_by(
            student_id=student.id,
            semester_number=semester_num
        ).first()

        if not sem_record:
            sem_record = SemesterRecord(
                student_id=student.id,
                semester_number=semester_num,
                track_or_cycle=track_or_cycle
            )
            db.session.add(sem_record)
            db.session.flush()

        sem_record.track_or_cycle = track_or_cycle

        # Process Subjects
        total_credits = 0.0
        total_weighted_points = 0.0
        total_marks_earned = 0.0

        # Remove previous subjects for this semester to perform clean sync
        SubjectRecord.query.filter_by(semester_id=sem_record.id).delete()

        for s_data in subjects_data:
            code = s_data.get("code")
            name = s_data.get("name", code)
            credits = float(s_data.get("credits", 3.0))
            components = s_data.get("components", {})
            max_marks = float(s_data.get("max_marks", 100.0))
            att_pct = float(s_data.get("attendance_percentage", 85.0))

            # Sum total earned marks
            sub_total = sum(float(v) for v in components.values() if v is not None)
            pct = (sub_total / max_marks * 100) if max_marks > 0 else 0.0
            grade, grade_points = cls.get_grade_points(pct)

            sub_record = SubjectRecord(
                semester_id=sem_record.id,
                student_id=student.id,
                code=code,
                name=name,
                credits=credits,
                total_marks=round(sub_total, 1),
                max_marks=max_marks,
                grade=grade,
                grade_points=grade_points,
                attendance_percentage=att_pct
            )
            sub_record.set_components(components)
            db.session.add(sub_record)

            total_credits += credits
            total_marks_earned += sub_total
            total_weighted_points += (grade_points * credits)

        # Update Semester totals
        sem_record.total_credits = total_credits
        sem_record.total_marks = total_marks_earned
        sem_record.sgpa = round(total_weighted_points / total_credits, 2) if total_credits > 0 else 0.0

        db.session.flush()

        # Recalculate Student Cumulative CGPA across prior completed semesters
        all_semesters = SemesterRecord.query.filter_by(student_id=student.id).all()
        prior_semesters = [s for s in all_semesters if s.semester_number < student.current_semester and s.sgpa > 0]
        if not prior_semesters:
            if student.current_semester == 1:
                prior_semesters = [s for s in all_semesters if s.semester_number == 1 and s.sgpa > 0]
            else:
                prior_semesters = [s for s in all_semesters if s.sgpa > 0]

        cum_credits = sum(s.total_credits for s in prior_semesters)
        cum_weighted = sum(s.sgpa * s.total_credits for s in prior_semesters)
        student.current_cgpa = round(cum_weighted / cum_credits, 2) if cum_credits > 0 else 0.0

        db.session.commit()
        return sem_record, None

    @classmethod
    def save_onboarding(cls, student_id, current_semester, career_role, previous_sgpas):
        """
        Saves student current semester, target career role, and previous SGPAs,
        recalculates cumulative CGPA, and builds a personalized timetable.
        """
        student = Student.query.get(student_id)
        if not student:
            return None, "Student not found"

        student.current_semester = int(current_semester)
        student.career_role = str(career_role)

        SEM_CREDITS = {1: 18.0, 2: 27.0, 3: 25.0, 4: 25.0}

        # Any semester >= current_semester is current or upcoming, NOT a completed prior semester.
        # Reset sgpa to 0 so it is never included in cumulative CGPA calculation.
        future_or_current = SemesterRecord.query.filter(
            SemesterRecord.student_id == student.id,
            SemesterRecord.semester_number >= student.current_semester
        ).all()
        for f_sem in future_or_current:
            f_sem.sgpa = 0.0

        for sem_str, sgpa_val in (previous_sgpas or {}).items():
            try:
                sem_num = int(sem_str)
                sgpa = float(sgpa_val)
            except (ValueError, TypeError):
                continue

            # Only record completed previous semesters
            if sem_num >= student.current_semester:
                continue

            sem_record = SemesterRecord.query.filter_by(
                student_id=student.id,
                semester_number=sem_num
            ).first()

            if not sem_record:
                sem_record = SemesterRecord(
                    student_id=student.id,
                    semester_number=sem_num,
                    total_credits=SEM_CREDITS.get(sem_num, 25.0),
                    sgpa=sgpa
                )
                db.session.add(sem_record)
            else:
                sem_record.sgpa = sgpa
                if sem_record.total_credits == 0:
                    sem_record.total_credits = SEM_CREDITS.get(sem_num, 25.0)

        db.session.flush()

        all_semesters = SemesterRecord.query.filter_by(student_id=student.id).all()
        prior_semesters = [s for s in all_semesters if s.semester_number < student.current_semester and s.sgpa > 0]

        cum_credits = sum(s.total_credits for s in prior_semesters)
        cum_weighted = sum(s.sgpa * s.total_credits for s in prior_semesters)
        student.current_cgpa = round(cum_weighted / cum_credits, 2) if cum_credits > 0 else 0.0

        db.session.commit()

        from backend.services.scheduling_service import scheduling_service
        scheduling_service.generate_career_weighted_plan(
            student_id=student.id,
            current_semester=student.current_semester,
            career_role=student.career_role
        )

        return cls.get_full_profile(student.id), None

    @classmethod
    def get_full_profile(cls, student_id):
        student = Student.query.get(student_id)
        if not student:
            return None

        semesters = SemesterRecord.query.filter_by(student_id=student.id).order_by(SemesterRecord.semester_number).all()
        sem_list = [s.to_dict(include_subjects=True) for s in semesters]

        all_subjects = SubjectRecord.query.filter_by(student_id=student.id).all()
        
        prior_semesters = [s for s in semesters if s.semester_number < student.current_semester and s.sgpa > 0]
        if not prior_semesters and student.current_semester == 1:
            prior_semesters = [s for s in semesters if s.semester_number == 1 and s.sgpa > 0]

        total_earned_credits = sum(s.total_credits for s in prior_semesters)
        cum_weighted = sum(s.sgpa * s.total_credits for s in prior_semesters)
        calculated_cgpa = round(cum_weighted / total_earned_credits, 2) if total_earned_credits > 0 else 0.0

        if student.current_cgpa != calculated_cgpa:
            student.current_cgpa = calculated_cgpa
            db.session.commit()

        # Academic Health Score Calculation (0-100)
        # Based purely on CGPA standing and credit progression (Zero attendance dependency)
        if student.current_cgpa > 0:
            cgpa_part = (student.current_cgpa / 10.0) * 80.0 # up to 80 pts
            cred_part = min(20.0, (total_earned_credits / 40.0) * 20.0) # up to 20 pts
            health_score = int(round(cgpa_part + cred_part))
        else:
            health_score = 0

        # Calculate completed study hours and streak
        completed_tasks = StudyTask.query.filter_by(student_id=student.id, status="completed").all()
        logged_hours = sum(t.duration_hours for t in completed_tasks)
        streak_days = min(7, len(completed_tasks)) if completed_tasks else 0

        goal = AcademicGoal.query.filter_by(student_id=student.id).first()

        return {
            "student": student.to_dict(),
            "semesters": sem_list,
            "total_semesters_recorded": len(sem_list),
            "total_credits": round(total_earned_credits, 1),
            "total_credits_earned": round(total_earned_credits, 1),
            "current_cgpa": student.current_cgpa,
            "target_cgpa": student.target_cgpa,
            "health_score": health_score,
            "logged_study_hours": round(logged_hours, 1),
            "streak_days": streak_days,
            "goal": goal.to_dict() if goal else {
                "target_cgpa": student.target_cgpa,
                "target_sgpa": 9.38,
                "target_semester": 2
            }
        }

academic_service = AcademicService()

