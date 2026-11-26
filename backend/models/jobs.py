from datetime import datetime
import json
from backend.database.db import db

class Job(db.Model):
    __tablename__ = "jobs"

    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.String(80), unique=True, nullable=False, index=True)
    company_name = db.Column(db.String(120), nullable=False, index=True)
    company_logo = db.Column(db.String(255), default="")
    title = db.Column(db.String(160), nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, index=True) # SDE, Frontend, AI/ML, Cloud/DevOps, Data, etc.
    description = db.Column(db.Text, nullable=False)
    responsibilities = db.Column(db.Text, default="[]") # JSON list
    qualifications = db.Column(db.Text, default="[]")   # JSON list
    location = db.Column(db.String(120), default="Bengaluru, Karnataka")
    work_mode = db.Column(db.String(40), default="Hybrid") # Remote, Hybrid, On-site
    employment_type = db.Column(db.String(40), default="Full-time") # Full-time, Internship
    experience_level = db.Column(db.String(60), default="Entry Level / Freshers")
    salary_range = db.Column(db.String(80), default="₹12 - ₹18 LPA")
    stipend = db.Column(db.String(80), default="")
    skills = db.Column(db.Text, default="[]") # JSON list of strings
    min_cgpa = db.Column(db.Float, default=7.0)
    max_active_backlogs = db.Column(db.Integer, default=0)
    eligible_branches = db.Column(db.Text, default="[\"CSE\", \"IT\", \"ECE\"]") # JSON list
    eligible_degrees = db.Column(db.Text, default="[\"B.Tech\", \"M.Tech\", \"MCA\"]") # JSON list
    application_deadline = db.Column(db.String(40), default="")
    source_url = db.Column(db.String(255), default="")
    is_verified = db.Column(db.Boolean, default=True)
    is_demo = db.Column(db.Boolean, default=False)
    posted_date = db.Column(db.String(40), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_responsibilities(self):
        try:
            return json.loads(self.responsibilities or "[]")
        except Exception:
            return []

    def get_qualifications(self):
        try:
            return json.loads(self.qualifications or "[]")
        except Exception:
            return []

    def get_skills(self):
        try:
            return json.loads(self.skills or "[]")
        except Exception:
            return []

    def get_eligible_branches(self):
        try:
            return json.loads(self.eligible_branches or "[]")
        except Exception:
            return []

    def get_eligible_degrees(self):
        try:
            return json.loads(self.eligible_degrees or "[]")
        except Exception:
            return []

    def to_dict(self):
        return {
            "id": self.id,
            "job_id": self.job_id,
            "company": self.company_name,
            "company_name": self.company_name,
            "company_logo": self.company_logo or "",
            "title": self.title,
            "category": self.category,
            "description": self.description,
            "responsibilities": self.get_responsibilities(),
            "qualifications": self.get_qualifications(),
            "location": self.location,
            "work_mode": self.work_mode,
            "employment_type": self.employment_type,
            "job_type": self.employment_type or "Full-time",
            "experience_level": self.experience_level,
            "salary_range": self.salary_range,
            "stipend": self.stipend or "",
            "skills": self.get_skills(),
            "min_cgpa": self.min_cgpa,
            "max_active_backlogs": self.max_active_backlogs,
            "eligible_branches": self.get_eligible_branches(),
            "eligible_degrees": self.get_eligible_degrees(),
            "application_deadline": self.application_deadline,
            "source_url": self.source_url,
            "apply_url": self.source_url,
            "is_verified": self.is_verified,
            "is_demo": self.is_demo,
            "posted_date": self.posted_date,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

class SavedJob(db.Model):
    __tablename__ = "saved_jobs"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=False)
    saved_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    job = db.relationship("Job", backref=db.backref("saved_by_students", cascade="all, delete-orphan"))

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "job_id": self.job_id,
            "saved_at": self.saved_at.isoformat() if self.saved_at else None,
            "job": self.job.to_dict() if self.job else None
        }
