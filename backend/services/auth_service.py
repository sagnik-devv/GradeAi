import re
from sqlalchemy import func
from backend.database.db import db
from backend.models.student import Student
from backend.models.academic import SemesterRecord, SubjectRecord
from backend.models.career import CareerProfile
from backend.services.academic_service import academic_service

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class AuthService:
    @staticmethod
    def register_student(full_name: str, email: str, password: str, confirm_password: str, optional_data: dict = None):
        name = (full_name or "").strip()
        email_norm = (email or "").strip().lower()
        optional_data = optional_data or {}

        if not name or len(name) < 2:
            return None, "Full name must be at least 2 characters.", 400
        if not EMAIL_REGEX.match(email_norm):
            return None, "Please enter a valid email address.", 400
        if not password or len(password) < 8:
            return None, "Password must be at least 8 characters long.", 400
        if password != confirm_password:
            return None, "Passwords do not match.", 400

        existing = Student.query.filter(func.lower(Student.email) == email_norm).first()
        if existing:
            return None, "An account with this email already exists.", 409

        try:
            grad_year = int(optional_data.get("graduation_year") or 2029)
        except (ValueError, TypeError):
            grad_year = 2029

        try:
            curr_sem = int(optional_data.get("current_semester") or 1)
            curr_sem = max(1, min(8, curr_sem))
        except (ValueError, TypeError):
            curr_sem = 1

        spec = (optional_data.get("specialization") or "B.Tech (CSE - AI and ML)").strip()
        student = Student(
            name=name,
            email=email_norm,
            university=(optional_data.get("university") or "Lovely Professional University (LPU)").strip(),
            degree=(optional_data.get("degree") or "Bachelor of Technology").strip(),
            specialization=spec,
            program=spec,
            graduation_year=grad_year,
            current_semester=curr_sem,
            career_role=(optional_data.get("career_role") or "Full Stack Software Engineer").strip(),
            onboarding_completed=False,
            current_cgpa=0.0,
            target_cgpa=9.0,
        )
        student.set_password(password)
        db.session.add(student)
        db.session.flush()

        career_profile = CareerProfile(
            student_id=student.id,
            target_role=student.career_role,
        )
        db.session.add(career_profile)
        db.session.commit()
        return student, None, 201

    @staticmethod
    def authenticate_student(email: str, password: str):
        email_norm = (email or "").strip().lower()
        if not email_norm or not password:
            return None, "Email and password are required."

        student = Student.query.filter(func.lower(Student.email) == email_norm).first()
        if not student or not student.check_password(password):
            return None, "Invalid email or password."

        return student, None

    @staticmethod
    def update_onboarding_or_profile(student: Student, data: dict, mark_onboarded: bool = False):
        if "full_name" in data and str(data["full_name"]).strip():
            student.name = str(data["full_name"]).strip()
        elif "name" in data and str(data["name"]).strip():
            student.name = str(data["name"]).strip()

        if "university" in data and str(data["university"]).strip():
            student.university = str(data["university"]).strip()
        if "degree" in data and str(data["degree"]).strip():
            student.degree = str(data["degree"]).strip()
        if "specialization" in data and str(data["specialization"]).strip():
            spec = str(data["specialization"]).strip()
            student.specialization = spec
            student.program = spec
        if "career_role" in data and str(data["career_role"]).strip():
            student.career_role = str(data["career_role"]).strip()
        if "current_semester" in data and data["current_semester"] is not None:
            try:
                sem = int(data["current_semester"])
                if 1 <= sem <= 8:
                    student.current_semester = sem
            except (ValueError, TypeError):
                pass
        if "graduation_year" in data and data["graduation_year"] is not None:
            try:
                student.graduation_year = int(data["graduation_year"])
            except (ValueError, TypeError):
                pass
        if "target_cgpa" in data and data["target_cgpa"] is not None:
            try:
                t = float(data["target_cgpa"])
                if 0.0 <= t <= 10.0:
                    student.target_cgpa = t
            except (ValueError, TypeError):
                pass

        if mark_onboarded:
            student.onboarding_completed = True

        db.session.commit()
        return student

    @staticmethod
    def migrate_local_academic_data(student: Student, payload: dict):
        """
        Safely imports existing localStorage semester/subject data into the
        authenticated student's DB account without silently overwriting existing server records.
        """
        semesters_payload = payload.get("semesters") or {}
        overwrite = bool(payload.get("overwrite", False))

        imported = []
        skipped = []
        errors = []

        for sem_key, sem_data in semesters_payload.items():
            try:
                sem_num = int(sem_key)
                if sem_num < 1 or sem_num > 8:
                    continue
            except (ValueError, TypeError):
                continue

            if not isinstance(sem_data, dict):
                continue

            existing_sem = SemesterRecord.query.filter_by(
                student_id=student.id,
                semester_number=sem_num,
            ).first()
            has_existing_subjects = bool(existing_sem and existing_sem.subjects.count() > 0)

            if has_existing_subjects and not overwrite:
                skipped.append(sem_num)
                continue

            subjects = sem_data.get("subjects") or []
            track_or_cycle = str(sem_data.get("track_or_cycle") or "default")

            # Validate subjects if provided
            valid_subjects = []
            for sub in subjects:
                if not isinstance(sub, dict) or not sub.get("code"):
                    continue
                try:
                    credits = float(sub.get("credits", 3.0))
                    max_marks = float(sub.get("max_marks", 100.0))
                    if credits <= 0 or max_marks <= 0:
                        continue
                except (ValueError, TypeError):
                    continue

                raw_comps = sub.get("components") or {}
                clean_comps = {}
                for ck, cv in raw_comps.items():
                    if cv is None or cv == "":
                        continue
                    try:
                        val = float(cv)
                        if val >= 0:
                            clean_comps[str(ck)] = val
                    except (ValueError, TypeError):
                        continue

                if clean_comps:
                    valid_subjects.append({
                        "code": str(sub["code"]).strip(),
                        "name": str(sub.get("name") or sub["code"]).strip(),
                        "credits": credits,
                        "max_marks": max_marks,
                        "attendance_percentage": float(sub.get("attendance_percentage", 85.0)),
                        "components": clean_comps,
                    })

            if valid_subjects:
                _, err = academic_service.sync_semester_marks(student.id, sem_num, track_or_cycle, valid_subjects)
                if err:
                    errors.append(f"Sem {sem_num}: {err}")
                else:
                    imported.append(sem_num)
            elif sem_data.get("sgpa") is not None and not existing_sem:
                try:
                    sgpa_val = float(sem_data["sgpa"])
                    credits_val = float(sem_data.get("total_credits") or 20.0)
                    if 0.0 < sgpa_val <= 10.0 and credits_val > 0:
                        rec = SemesterRecord(
                            student_id=student.id,
                            semester_number=sem_num,
                            track_or_cycle=track_or_cycle,
                            total_credits=credits_val,
                            sgpa=round(sgpa_val, 2),
                        )
                        db.session.add(rec)
                        db.session.flush()
                        imported.append(sem_num)
                except (ValueError, TypeError):
                    continue

        academic_service.recalculate_student_cgpa(student.id)
        db.session.commit()

        return {
            "imported_semesters": sorted(imported),
            "skipped_semesters": sorted(skipped),
            "errors": errors,
            "current_cgpa": round(student.current_cgpa or 0.0, 2),
        }


auth_service = AuthService()
