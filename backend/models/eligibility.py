from datetime import datetime
import json
from backend.database.db import db

class Company(db.Model):
    __tablename__ = "companies"

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.String(60), unique=True, nullable=False, index=True) # e.g. "amazon", "microsoft"
    name = db.Column(db.String(120), nullable=False)
    logo = db.Column(db.String(255), default="")
    career_url = db.Column(db.String(255), default="")
    description = db.Column(db.Text, default="")
    tier = db.Column(db.String(40), default="Dream") # Super Dream (>15 LPA), Dream (8-15 LPA), Core (5-8 LPA), Mass (3-5 LPA)
    industry = db.Column(db.String(80), default="Technology / Software")

    # Relationship
    requirements = db.relationship("CompanyRequirement", backref="company", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self):
        return {
            "id": self.id,
            "company_id": self.company_id,
            "name": self.name,
            "logo": self.logo or "",
            "career_url": self.career_url or "",
            "description": self.description or "",
            "tier": self.tier or "Dream",
            "industry": self.industry or "Technology",
            "requirements": [r.to_dict() for r in self.requirements.all()]
        }

class CompanyRequirement(db.Model):
    __tablename__ = "company_requirements"

    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id"), nullable=False)
    role_name = db.Column(db.String(120), default="Software Development Engineer")
    min_cgpa = db.Column(db.Float, default=7.0)
    max_active_backlogs = db.Column(db.Integer, default=0)
    max_history_backlogs = db.Column(db.Integer, default=2) # historical permitted
    eligible_degrees = db.Column(db.Text, default="[\"B.Tech\", \"M.Tech\", \"MCA\"]") # JSON list
    eligible_branches = db.Column(db.Text, default="[\"CSE\", \"IT\", \"ECE\"]")        # JSON list
    graduation_years = db.Column(db.Text, default="[2025, 2026]")                       # JSON list
    required_skills = db.Column(db.Text, default="[\"DSA\", \"C++\", \"Java\"]")       # JSON list
    selection_process = db.Column(db.Text, default="[\"Online Assessment\", \"Technical Interview 1\", \"Technical Interview 2\", \"HR Round\"]")
    package_lpa = db.Column(db.String(60), default="₹18 - ₹32 LPA")
    source_url = db.Column(db.String(255), default="")
    last_verified_date = db.Column(db.String(40), default="2026-02-15")
    notes = db.Column(db.Text, default="")

    def get_json_field(self, field_name, default):
        raw = getattr(self, field_name, None)
        try:
            return json.loads(raw) if raw else default
        except Exception:
            return default

    def to_dict(self):
        return {
            "id": self.id,
            "company_id": self.company_id,
            "role_name": self.role_name,
            "min_cgpa": self.min_cgpa,
            "max_active_backlogs": self.max_active_backlogs,
            "max_history_backlogs": self.max_history_backlogs,
            "eligible_degrees": self.get_json_field("eligible_degrees", []),
            "eligible_branches": self.get_json_field("eligible_branches", []),
            "graduation_years": self.get_json_field("graduation_years", []),
            "required_skills": self.get_json_field("required_skills", []),
            "selection_process": self.get_json_field("selection_process", []),
            "package_lpa": self.package_lpa,
            "source_url": self.source_url or "",
            "last_verified_date": self.last_verified_date or "",
            "notes": self.notes or ""
        }
