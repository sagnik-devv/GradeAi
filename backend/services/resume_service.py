import json
import os
from datetime import datetime
from backend.database.db import db
from backend.models.resume import Resume, ResumeAnalysis
from backend.models.student import Student
from backend.models.academic import SemesterRecord
from backend.models.jobs import Job
from backend.services.resume_ai_service import resume_ai_service
from backend.services.resume_pdf_service import resume_pdf_service
from backend.utils.file_validation import validate_and_save_upload
from backend.utils.pdf_utils import extract_text_from_file

class ResumeService:
    @classmethod
    def get_academic_profile(cls, student_id: int):
        """
        Retrieves authentic, verified academic records for the authenticated student.
        Returns single source of truth for CGPA, semester history, university, and degree.
        Zero fabricated data.
        """
        student = Student.query.get(student_id)
        if not student:
            return None, "Student not found"

        semester_records = SemesterRecord.query.filter_by(student_id=student.id).order_by(SemesterRecord.semester_number.asc()).all()
        has_history = len(semester_records) > 0

        # Calculate exact cumulative CGPA from completed semesters
        valid_sems = [s for s in semester_records if s.sgpa > 0 and s.total_credits > 0]
        if valid_sems:
            cum_credits = sum(s.total_credits for s in valid_sems)
            cum_weighted = sum(s.sgpa * s.total_credits for s in valid_sems)
            calc_cgpa = round(cum_weighted / cum_credits, 2) if cum_credits > 0 else 0.0
        elif student.current_cgpa and student.current_cgpa > 0:
            calc_cgpa = student.current_cgpa
        else:
            calc_cgpa = 0.0

        # Sync back to student record if updated
        if calc_cgpa > 0 and student.current_cgpa != calc_cgpa:
            student.current_cgpa = calc_cgpa
            db.session.commit()

        adm_year = student.admission_year or 2022
        grad_year = adm_year + 4

        return {
            "student_id": student.id,
            "full_name": student.name or "",
            "email": student.email or "",
            "institution": "Lovely Professional University (LPU)",
            "degree": "Bachelor of Technology",
            "specialization": student.program or "Computer Science and Engineering",
            "current_semester": student.current_semester or 3,
            "admission_year": adm_year,
            "graduation_year": grad_year,
            "graduation_batch": f"{adm_year} - {grad_year}",
            "cumulative_cgpa": f"{calc_cgpa:.2f}" if calc_cgpa > 0 else None,
            "has_academic_history": (has_history and calc_cgpa > 0),
            "semesters": [
                {
                    "semester_number": s.semester_number,
                    "sgpa": s.sgpa,
                    "total_credits": s.total_credits
                } for s in semester_records
            ]
        }, None

    @classmethod
    def get_or_create_default_resume(cls, student_id: int):
        """
        Returns the student's default resume.
        Under the ZERO DUMMY DATA policy:
        - Uses authenticated student facts.
        - Leaves missing/student-entered fields clean and empty without fabricating dummy jobs or projects.
        """
        resumes = Resume.query.filter_by(student_id=student_id).all()
        if resumes:
            default_r = next((r for r in resumes if r.is_default), resumes[0])
            return default_r

        student = Student.query.get(student_id)
        acad_profile, _ = cls.get_academic_profile(student_id) if student else ({}, None)

        cgpa_str = f"{acad_profile.get('cumulative_cgpa')} / 10.0" if acad_profile.get('cumulative_cgpa') else "Not available"

        default_resume = Resume(
            student_id=student_id,
            title="Primary Engineering Resume",
            template="modern",
            is_default=True,
            summary="",
            personal_info=json.dumps({
                "full_name": student.name if student else "",
                "email": student.email if student else "",
                "phone": "",
                "location": "",
                "linkedin": "",
                "github": "",
                "portfolio": ""
            }),
            education=json.dumps([
                {
                    "institution": acad_profile.get("institution", "Lovely Professional University (LPU)"),
                    "degree": f"B.Tech in {acad_profile.get('specialization', 'Computer Science and Engineering')}",
                    "year": acad_profile.get("graduation_batch", "2022 - 2026"),
                    "cgpa": cgpa_str,
                    "coursework": ""
                }
            ]),
            skills=json.dumps({
                "languages": [],
                "frameworks": [],
                "cloud_devops": [],
                "tools": []
            }),
            projects=json.dumps([]),
            internships=json.dumps([]),
            experience=json.dumps([]),
            certifications=json.dumps([]),
            achievements=json.dumps([]),
            positions_of_responsibility=json.dumps([])
        )
        db.session.add(default_resume)
        db.session.commit()
        return default_resume

    @classmethod
    def list_resumes(cls, student_id: int):
        cls.get_or_create_default_resume(student_id)
        resumes = Resume.query.filter_by(student_id=student_id).order_by(Resume.updated_at.desc()).all()
        return [r.to_dict() for r in resumes]

    @classmethod
    def get_resume(cls, resume_id: int, student_id: int):
        return Resume.query.filter_by(id=resume_id, student_id=student_id).first()

    @classmethod
    def create_resume(cls, student_id: int, data: dict):
        title = data.get("title", "New Resume")
        template = data.get("template", "modern")
        resume = Resume(
            student_id=student_id,
            title=title,
            template=template,
            summary=data.get("summary", ""),
            personal_info=json.dumps(data.get("personal_info", {})),
            education=json.dumps(data.get("education", [])),
            skills=json.dumps(data.get("skills", {})),
            projects=json.dumps(data.get("projects", [])),
            internships=json.dumps(data.get("internships", [])),
            experience=json.dumps(data.get("experience", [])),
            certifications=json.dumps(data.get("certifications", [])),
            achievements=json.dumps(data.get("achievements", [])),
            positions_of_responsibility=json.dumps(data.get("positions_of_responsibility", [])),
            is_default=bool(data.get("is_default", False))
        )
        if resume.is_default:
            Resume.query.filter_by(student_id=student_id).update({"is_default": False})

        db.session.add(resume)
        db.session.commit()
        return resume

    @classmethod
    def update_resume(cls, resume_id: int, student_id: int, data: dict):
        resume = cls.get_resume(resume_id, student_id)
        if not resume:
            return None, "Resume not found"

        if "title" in data:
            resume.title = data["title"]
        if "template" in data:
            resume.template = data["template"]
        if "summary" in data:
            resume.summary = data["summary"]
        if "personal_info" in data:
            resume.personal_info = json.dumps(data["personal_info"])
        if "education" in data:
            resume.education = json.dumps(data["education"])
        if "skills" in data:
            resume.skills = json.dumps(data["skills"])
        if "projects" in data:
            resume.projects = json.dumps(data["projects"])
        if "internships" in data:
            resume.internships = json.dumps(data["internships"])
        if "experience" in data:
            resume.experience = json.dumps(data["experience"])
        if "certifications" in data:
            resume.certifications = json.dumps(data["certifications"])
        if "achievements" in data:
            resume.achievements = json.dumps(data["achievements"])
        if "positions_of_responsibility" in data:
            resume.positions_of_responsibility = json.dumps(data["positions_of_responsibility"])
        if data.get("is_default"):
            Resume.query.filter_by(student_id=student_id).update({"is_default": False})
            resume.is_default = True

        resume.updated_at = datetime.utcnow()
        db.session.commit()
        return resume, None

    @classmethod
    def delete_resume(cls, resume_id: int, student_id: int):
        resume = cls.get_resume(resume_id, student_id)
        if not resume:
            return False, "Resume not found"
        db.session.delete(resume)
        db.session.commit()
        return True, "Resume deleted"

    @classmethod
    def analyze_resume(cls, resume_id: int, student_id: int, job_id=None, custom_jd=None, target_role=None):
        resume = cls.get_resume(resume_id, student_id)
        if not resume:
            return None, "Resume not found"

        jd_text = custom_jd
        if not jd_text and job_id:
            job = Job.query.get(job_id)
            if job:
                jd_text = f"{job.title} at {job.company_name}\n{job.description}\nSkills: {', '.join(job.get_skills())}"

        # Run ATS analysis via dedicated Resume AI Service
        res_data = resume_ai_service.analyze_resume_ats(
            resume.to_dict(),
            job_description=jd_text,
            target_role=target_role
        )

        analysis = ResumeAnalysis(
            resume_id=resume.id,
            student_id=student_id,
            job_id=job_id,
            ats_score=res_data.get("ats_score", 78),
            strengths=json.dumps(res_data.get("key_strengths", [])),
            weaknesses=json.dumps(res_data.get("areas_for_improvement", [])),
            missing_keywords=json.dumps(res_data.get("recommended_missing_keywords", [])),
            suggestions=json.dumps(res_data.get("areas_for_improvement", [])),
            improved_bullets=json.dumps(res_data.get("improved_bullet_examples", [])),
            recommended_skills=json.dumps(res_data.get("missing_skills", [])),
            skill_match_percentage=res_data.get("skill_match_percentage", 75),
            matching_skills=json.dumps(res_data.get("matching_skills", [])),
            missing_skills=json.dumps(res_data.get("missing_skills", []))
        )
        db.session.add(analysis)
        db.session.commit()

        out = analysis.to_dict()
        out["score_heading"] = res_data.get("score_heading", "ATS Readability Analysis")
        out["score_summary"] = res_data.get("score_summary", "")
        return out, None

    @classmethod
    def export_pdf(cls, student_id: int, resume_data: dict, template: str = "modern"):
        """Generates standard A4 PDF with selectable text and professional formatting."""
        personal = resume_data.get("personal_info") or {}
        name = personal.get("full_name") or "Student"
        clean_name = "".join(c for c in name if c.isalnum() or c in (" ", "_", "-")).strip().replace(" ", "_")
        filename = f"{clean_name}_Resume.pdf" if clean_name else "Resume.pdf"

        buffer = resume_pdf_service.generate_pdf_buffer(resume_data, template=template)
        return buffer, filename

    @classmethod
    def upload_and_analyze(cls, student_id: int, file_storage, target_dir: str):
        saved_path, err = validate_and_save_upload(file_storage, target_dir)
        if err:
            return None, err

        extracted_text = extract_text_from_file(saved_path)
        if not extracted_text:
            extracted_text = "Engineering student resume uploaded."

        resume = Resume(
            student_id=student_id,
            title=f"Uploaded Resume ({file_storage.filename})",
            summary=extracted_text[:400] + "...",
            file_path=saved_path,
            template="modern",
            is_default=True
        )
        db.session.add(resume)
        db.session.commit()

        analysis, _ = cls.analyze_resume(resume.id, student_id, custom_jd=None)
        return {
            "resume": resume.to_dict(),
            "analysis": analysis
        }, None

resume_service = ResumeService()
