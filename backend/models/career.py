from datetime import datetime
import json
from backend.database.db import db

class CareerProfile(db.Model):
    __tablename__ = "career_profiles"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False, unique=True)
    target_role = db.Column(db.String(120), default="Full Stack Software Engineer")
    preferred_locations = db.Column(db.Text, default="[]")  # JSON list
    career_interests = db.Column(db.Text, default="[]")      # JSON list
    graduation_year = db.Column(db.Integer, default=2025)
    skills = db.Column(db.Text, default="[]")                # JSON list
    bio = db.Column(db.Text, default="")
    linkedin_url = db.Column(db.String(255), default="")
    github_url = db.Column(db.String(255), default="")
    portfolio_url = db.Column(db.String(255), default="")
    readiness_score = db.Column(db.Integer, default=65)      # 0-100
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship
    student = db.relationship("Student", backref=db.backref("career_profile", uselist=False))

    def get_preferred_locations(self):
        try:
            return json.loads(self.preferred_locations or "[]")
        except Exception:
            return []

    def set_preferred_locations(self, locs):
        self.preferred_locations = json.dumps(locs or [])

    def get_career_interests(self):
        try:
            return json.loads(self.career_interests or "[]")
        except Exception:
            return []

    def set_career_interests(self, interests):
        self.career_interests = json.dumps(interests or [])

    def get_skills(self):
        try:
            return json.loads(self.skills or "[]")
        except Exception:
            return []

    def set_skills(self, skills):
        self.skills = json.dumps(skills or [])

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "target_role": self.target_role,
            "preferred_locations": self.get_preferred_locations(),
            "career_interests": self.get_career_interests(),
            "graduation_year": self.graduation_year,
            "skills": self.get_skills(),
            "bio": self.bio or "",
            "linkedin_url": self.linkedin_url or "",
            "github_url": self.github_url or "",
            "portfolio_url": self.portfolio_url or "",
            "readiness_score": self.readiness_score or 0,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
