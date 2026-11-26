from datetime import datetime, date
from backend.database.db import db

class StudyPlan(db.Model):
    __tablename__ = "study_plans"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    title = db.Column(db.String(120), nullable=False, default="Master Academic Study Plan")
    target_exam = db.Column(db.String(120), default="End Term Examinations")
    daily_study_hours = db.Column(db.Float, default=3.0)
    start_date = db.Column(db.Date, default=date.today)
    end_date = db.Column(db.Date, nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    tasks = db.relationship("StudyTask", backref="study_plan", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self, include_tasks=True):
        data = {
            "id": self.id,
            "student_id": self.student_id,
            "title": self.title,
            "target_exam": self.target_exam,
            "daily_study_hours": self.daily_study_hours,
            "start_date": self.start_date.isoformat() if self.start_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
        if include_tasks:
            data["tasks"] = [t.to_dict() for t in self.tasks.all()]
        return data


class StudentCertification(db.Model):
    __tablename__ = "student_certifications"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    cert_id = db.Column(db.String(80), nullable=False, index=True)
    title = db.Column(db.String(200), nullable=False)
    provider = db.Column(db.String(120), default="Industry")
    domain = db.Column(db.String(120), default="General")
    level = db.Column(db.String(50), default="Intermediate")
    estimated_duration = db.Column(db.String(100), default="8-10 Weeks")
    progress_pct = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(30), default="selected") # "selected", "in_progress", "completed"
    priority = db.Column(db.String(20), default="high") # "high", "medium", "low"
    target_date = db.Column(db.String(30), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "cert_id": self.cert_id,
            "title": self.title,
            "provider": self.provider,
            "domain": self.domain,
            "level": self.level,
            "estimated_duration": self.estimated_duration,
            "progress_pct": round(self.progress_pct, 1),
            "status": self.status,
            "priority": self.priority,
            "target_date": self.target_date,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }


