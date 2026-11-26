from datetime import datetime
import json
from backend.database.db import db

class Resume(db.Model):
    __tablename__ = "resumes"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    title = db.Column(db.String(120), default="Primary Resume")
    template = db.Column(db.String(60), default="modern") # modern, minimal, technical
    personal_info = db.Column(db.Text, default="{}")       # JSON object: name, email, phone, location, links
    summary = db.Column(db.Text, default="")
    education = db.Column(db.Text, default="[]")           # JSON list of edu items
    skills = db.Column(db.Text, default="{}")              # JSON dict: languages, frameworks, developer_tools, core_concepts
    projects = db.Column(db.Text, default="[]")            # JSON list of projects
    internships = db.Column(db.Text, default="[]")         # JSON list of internships
    experience = db.Column(db.Text, default="[]")          # JSON list of work exp
    certifications = db.Column(db.Text, default="[]")      # JSON list of certs
    achievements = db.Column(db.Text, default="[]")        # JSON list of achievements
    positions_of_responsibility = db.Column(db.Text, default="[]") # JSON list
    file_path = db.Column(db.String(255), default="")
    is_default = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    analyses = db.relationship("ResumeAnalysis", backref="resume", cascade="all, delete-orphan", lazy="dynamic")

    def get_json_field(self, field_name, default):
        raw = getattr(self, field_name, None)
        try:
            return json.loads(raw) if raw else default
        except Exception:
            return default

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "title": self.title,
            "template": self.template or "modern",
            "personal_info": self.get_json_field("personal_info", {}),
            "summary": self.summary or "",
            "education": self.get_json_field("education", []),
            "skills": self.get_json_field("skills", {}),
            "projects": self.get_json_field("projects", []),
            "internships": self.get_json_field("internships", []),
            "experience": self.get_json_field("experience", []),
            "certifications": self.get_json_field("certifications", []),
            "achievements": self.get_json_field("achievements", []),
            "positions_of_responsibility": self.get_json_field("positions_of_responsibility", []),
            "file_path": self.file_path or "",
            "is_default": self.is_default,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }

class ResumeAnalysis(db.Model):
    __tablename__ = "resume_analyses"

    id = db.Column(db.Integer, primary_key=True)
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=True)
    ats_score = db.Column(db.Integer, default=75) # 0-100 estimate
    strengths = db.Column(db.Text, default="[]")  # JSON list
    weaknesses = db.Column(db.Text, default="[]") # JSON list
    missing_keywords = db.Column(db.Text, default="[]") # JSON list
    suggestions = db.Column(db.Text, default="[]") # JSON list
    improved_bullets = db.Column(db.Text, default="[]") # JSON list of {before, after, rationale}
    recommended_skills = db.Column(db.Text, default="[]") # JSON list
    skill_match_percentage = db.Column(db.Integer, default=0) # 0-100
    matching_skills = db.Column(db.Text, default="[]") # JSON list
    missing_skills = db.Column(db.Text, default="[]")  # JSON list
    analyzed_at = db.Column(db.DateTime, default=datetime.utcnow)

    def get_json_field(self, field_name, default):
        raw = getattr(self, field_name, None)
        try:
            return json.loads(raw) if raw else default
        except Exception:
            return default

    def to_dict(self):
        return {
            "id": self.id,
            "resume_id": self.resume_id,
            "student_id": self.student_id,
            "job_id": self.job_id,
            "ats_score": self.ats_score,
            "strengths": self.get_json_field("strengths", []),
            "weaknesses": self.get_json_field("weaknesses", []),
            "missing_keywords": self.get_json_field("missing_keywords", []),
            "suggestions": self.get_json_field("suggestions", []),
            "improved_bullets": self.get_json_field("improved_bullets", []),
            "recommended_skills": self.get_json_field("recommended_skills", []),
            "skill_match_percentage": self.skill_match_percentage,
            "matching_skills": self.get_json_field("matching_skills", []),
            "missing_skills": self.get_json_field("missing_skills", []),
            "analyzed_at": self.analyzed_at.isoformat() if self.analyzed_at else None
        }
