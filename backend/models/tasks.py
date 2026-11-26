from datetime import datetime
from backend.database.db import db

class StudyTask(db.Model):
    __tablename__ = "study_tasks"

    id = db.Column(db.Integer, primary_key=True)
    study_plan_id = db.Column(db.Integer, db.ForeignKey("study_plans.id"), nullable=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    title = db.Column(db.String(255), nullable=False)
    subject_code = db.Column(db.String(20), nullable=False)
    topic = db.Column(db.String(255), nullable=True)
    scheduled_date = db.Column(db.String(20), nullable=False) # e.g. "2026-11-10"
    day_name = db.Column(db.String(10), default="Mon") # "Mon", "Tue", etc.
    time_window = db.Column(db.String(50), default="09:00 AM - 10:30 AM")
    duration_hours = db.Column(db.Float, default=1.5)
    priority = db.Column(db.String(20), default="medium") # "high", "medium", "low"
    status = db.Column(db.String(20), default="pending") # "pending", "completed", "missed", "rescheduled"
    task_type = db.Column(db.String(30), default="course") # "course", "backlog", "certification", "revision"
    is_backlog = db.Column(db.Boolean, default=False)
    is_certification = db.Column(db.Boolean, default=False)
    cert_id = db.Column(db.String(80), nullable=True)
    semester_number = db.Column(db.Integer, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        # Determine subject category for UI color tagging
        code_upper = self.subject_code.upper()
        if self.is_backlog:
            subject_class = "backlog"
        elif self.is_certification or self.subject_code == "CAREER":
            subject_class = "career"
        elif "MTH" in code_upper:
            subject_class = "math"
        elif "CSE" in code_upper:
            subject_class = "cse"
        elif "INT" in code_upper:
            subject_class = "dbms"
        elif "PHY" in code_upper:
            subject_class = "phy"
        else:
            subject_class = "general"

        return {
            "id": self.id,
            "study_plan_id": self.study_plan_id,
            "student_id": self.student_id,
            "title": self.title,
            "subject_code": self.subject_code,
            "subject_class": subject_class,
            "task_type": self.task_type or ("backlog" if self.is_backlog else ("certification" if self.is_certification else "course")),
            "is_backlog": bool(self.is_backlog),
            "is_certification": bool(self.is_certification or self.subject_code == "CAREER"),
            "cert_id": self.cert_id,
            "semester_number": self.semester_number,
            "topic": self.topic or self.title,
            "scheduled_date": self.scheduled_date,
            "day_name": self.day_name,
            "time_window": self.time_window,
            "day": self.day_name,
            "time": self.time_window,
            "duration": f"{self.duration_hours} hrs",
            "duration_hours": self.duration_hours,
            "priority": self.priority,
            "status": self.status,
            "completed": (self.status == "completed"),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

