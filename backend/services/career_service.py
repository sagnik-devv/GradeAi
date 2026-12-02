import json
from datetime import datetime
from backend.database.db import db
from backend.models.student import Student
from backend.models.career import CareerProfile
from backend.models.jobs import Job, SavedJob
from backend.models.applications import JobApplication
from backend.models.resume import Resume, ResumeAnalysis
from backend.models.academic import SemesterRecord
from backend.services.academic_service import academic_service

class CareerService:
    @classmethod
    def get_or_create_career_profile(cls, student_id):
        profile = CareerProfile.query.filter_by(student_id=student_id).first()
        student = Student.query.get(student_id)
        if not profile:
            profile = CareerProfile(
                student_id=student_id,
                target_role=student.career_role if student and student.career_role else "Full Stack Software Engineer",
                graduation_year=2025,
                bio=f"Pre-final / Final year engineering student specializing in {student.program if student else 'Computer Science'}.",
                readiness_score=72
            )
            # Default skills based on role
            role_skills = {
                "Cloud & DevOps Engineer": ["Docker", "Kubernetes", "Linux", "AWS", "CI/CD", "Terraform", "Python", "Git"],
                "Full Stack Software Engineer": ["React.js", "Node.js", "JavaScript (ES6+)", "Python", "SQL", "HTML5/CSS3", "REST APIs", "Git"],
                "AI & Machine Learning Engineer": ["Python", "PyTorch", "TensorFlow", "Scikit-Learn", "Data Structures", "SQL", "Pandas", "Math/Stats"],
                "Data Scientist / Data Analyst": ["Advanced SQL", "Python", "Power BI", "Tableau", "Pandas", "Statistics", "Data Modeling"],
                "Cybersecurity Analyst": ["Network Security", "Linux", "SIEM (Splunk)", "Wireshark", "Python", "Cryptography", "TCP/IP"]
            }
            profile.set_skills(role_skills.get(profile.target_role, ["C++", "Python", "Data Structures", "SQL", "Git"]))
            profile.set_preferred_locations(["Bengaluru", "Hyderabad", "Pune", "Delhi-NCR", "Remote"])
            profile.set_career_interests(["High-scale Systems", "Cloud Automation", "Product Engineering"])
            db.session.add(profile)
            db.session.commit()
        return profile

    @classmethod
    def calculate_readiness_score(cls, student_id):
        """
        Dynamically calculates student's placement readiness score (0-100) based on:
        - CGPA standing (up to 30 pts)
        - Profile & Resume completeness / ATS score (up to 30 pts)
        - Active applications & interview pipeline (up to 20 pts)
        - Skills & Certification alignment (up to 20 pts)
        """
        student = Student.query.get(student_id)
        profile = cls.get_or_create_career_profile(student_id)
        
        # 1. CGPA standing (30 pts max)
        cgpa = student.current_cgpa if student and student.current_cgpa else 7.0
        cgpa_pts = min(30, (cgpa / 10.0) * 30.0)

        # 2. Resume & ATS score (30 pts max)
        latest_analysis = ResumeAnalysis.query.filter_by(student_id=student_id).order_by(ResumeAnalysis.analyzed_at.desc()).first()
        resumes_count = Resume.query.filter_by(student_id=student_id).count()
        if latest_analysis:
            resume_pts = min(30, (latest_analysis.ats_score / 100.0) * 25.0 + (5 if resumes_count > 0 else 0))
        elif resumes_count > 0:
            resume_pts = 20.0
        else:
            resume_pts = 10.0

        # 3. Application Pipeline (20 pts max)
        apps_count = JobApplication.query.filter_by(student_id=student_id).count()
        interviews_count = JobApplication.query.filter(
            JobApplication.student_id == student_id,
            JobApplication.status.in_(["Interview Scheduled", "Shortlisted", "Selected", "Offer Received"])
        ).count()
        app_pts = min(20, (apps_count * 3.0) + (interviews_count * 5.0))

        # 4. Skills & Profile Completeness (20 pts max)
        skills = profile.get_skills()
        skill_pts = min(20, len(skills) * 2.5 + (5 if profile.bio else 0))

        total_score = int(round(cgpa_pts + resume_pts + app_pts + skill_pts))
        total_score = max(35, min(98, total_score))
        
        if profile.readiness_score != total_score:
            profile.readiness_score = total_score
            db.session.commit()

        return total_score

    @classmethod
    def get_dashboard_data(cls, student_id):
        student = Student.query.get(student_id)
        profile = cls.get_or_create_career_profile(student_id)
        readiness_score = cls.calculate_readiness_score(student_id)

        # Statistics
        total_jobs = Job.query.filter(Job.job_id.startswith("JOOBLE-"), Job.is_demo == False).count()
        total_apps = JobApplication.query.filter_by(student_id=student_id).count()
        interviews = JobApplication.query.filter(
            JobApplication.student_id == student_id,
            JobApplication.status == "Interview Scheduled"
        ).count()
        shortlisted = JobApplication.query.filter(
            JobApplication.student_id == student_id,
            JobApplication.status.in_(["Shortlisted", "Selected", "Offer Received"])
        ).count()
        saved_jobs_count = SavedJob.query.filter_by(student_id=student_id).count()

        # Recent applications (last 5)
        recent_apps = JobApplication.query.filter_by(student_id=student_id).order_by(JobApplication.updated_at.desc()).limit(5).all()

        # Recommended opportunities (top 4 matching role)
        from backend.services.job_service import job_service
        recommended_jobs = job_service.get_recommended_jobs(student_id, limit=4)

        # Default Resume & Analysis
        default_resume = Resume.query.filter_by(student_id=student_id, is_default=True).first()
        if not default_resume:
            default_resume = Resume.query.filter_by(student_id=student_id).order_by(Resume.updated_at.desc()).first()

        latest_analysis = None
        if default_resume:
            latest_analysis = ResumeAnalysis.query.filter_by(resume_id=default_resume.id).order_by(ResumeAnalysis.analyzed_at.desc()).first()

        # Upcoming application deadlines (real Jooble jobs with deadlines)
        upcoming_jobs = Job.query.filter(
            Job.job_id.startswith("JOOBLE-"),
            Job.is_demo == False,
            Job.application_deadline != ""
        ).order_by(Job.application_deadline.asc()).limit(4).all()

        # Personalized recommendations
        recommendations = cls.generate_career_recommendations(student, profile, readiness_score)

        return {
            "student": {
                "id": student.id if student else student_id,
                "name": student.name if student else "Engineering Scholar",
                "email": student.email if student else "student@gradewise.ai",
                "program": student.program if student else "B.Tech (CSE - AI and ML)",
                "current_semester": student.current_semester if student else 3,
                "current_cgpa": academic_service.get_student_cgpa(student.id) if student else 0.0
            },
            "career_profile": profile.to_dict(),
            "readiness_score": readiness_score,
            "readiness_band": "High Placement Readiness" if readiness_score >= 80 else ("Good Candidate Profile" if readiness_score >= 65 else "Needs Placement Preparation"),
            "statistics": {
                "jobs_available": total_jobs,
                "applications_submitted": total_apps,
                "interviews_scheduled": interviews,
                "shortlisted_applications": shortlisted,
                "saved_jobs": saved_jobs_count
            },
            "recommended_jobs": recommended_jobs,
            "recent_applications": [app.to_dict() for app in recent_apps],
            "resume_status": {
                "has_resume": default_resume is not None,
                "resume_id": default_resume.id if default_resume else None,
                "resume_title": default_resume.title if default_resume else None,
                "ats_score": latest_analysis.ats_score if latest_analysis else (72 if default_resume else None),
                "analyzed_at": latest_analysis.analyzed_at.isoformat() if latest_analysis else None
            },
            "upcoming_deadlines": [j.to_dict() for j in upcoming_jobs],
            "career_recommendations": recommendations
        }

    @classmethod
    def generate_career_recommendations(cls, student, profile, readiness_score):
        target_role = profile.target_role or "Software Engineer"
        cgpa = academic_service.get_student_cgpa(student.id) if student else 0.0
        recs = []

        if cgpa < 7.5:
            recs.append({
                "category": "Academic Eligibility",
                "icon": "fa-chart-line",
                "title": f"Elevate Current CGPA to 7.50+ for Tier-1 Placement Filters",
                "description": f"Your current CGPA is {cgpa:.2f}. Companies like Microsoft and Adobe require 7.50+. A targeted SGPA of 8.20 in your upcoming semester will unlock 100% of Super Dream drives.",
                "action_label": "Open Target CGPA Forecaster",
                "action_url": "../copilot.html"
            })

        recs.append({
            "category": "Placement Skill Drill",
            "icon": "fa-laptop-code",
            "title": f"Master Core Data Structures & System Design for {target_role}",
            "description": "Complete at least 50 LeetCode Medium problems covering Binary Trees, Graphs, and Dynamic Programming to qualify in campus coding rounds.",
            "action_label": "View Curated Timetable",
            "action_url": "../timetable.html"
        })

        recs.append({
            "category": "Industry Credential",
            "icon": "fa-certificate",
            "title": f"Schedule High-Signal Certification Prep into Study Plan",
            "description": f"Verified credentials like CKA (for DevOps) or AWS Certified Developer significantly increase shortlisting rates by 40% across recruiter ATS systems.",
            "action_label": "Browse 60+ Domain Certifications",
            "action_url": "../copilot.html#domain-certifications-section"
        })

        recs.append({
            "category": "Resume Optimization",
            "icon": "fa-file-invoice",
            "title": "Quantify Engineering Projects with Action Metrics",
            "description": "Ensure every project bullet point includes measurable performance impact (e.g. latency, throughput, scale, test coverage) to maximize ATS score.",
            "action_label": "Open AI Resume Builder",
            "action_url": "resume.html"
        })

        return recs

career_service = CareerService()
