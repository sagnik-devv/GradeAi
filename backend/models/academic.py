import json
from datetime import datetime
from backend.database.db import db

class SemesterRecord(db.Model):
    __tablename__ = "semester_records"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    semester_number = db.Column(db.Integer, nullable=False)
    track_or_cycle = db.Column(db.String(50), default="default")
    total_credits = db.Column(db.Float, default=0.0)
    total_marks = db.Column(db.Float, default=0.0)
    sgpa = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    subjects = db.relationship("SubjectRecord", backref="semester", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self, include_subjects=True):
        data = {
            "id": self.id,
            "student_id": self.student_id,
            "semester_number": self.semester_number,
            "track_or_cycle": self.track_or_cycle,
            "total_credits": round(self.total_credits, 1),
            "total_marks": round(self.total_marks, 1),
            "sgpa": round(self.sgpa, 2),
            "created_at": self.created_at.isoformat() if self.created_at else None
        }
        if include_subjects:
            data["subjects"] = [s.to_dict() for s in self.subjects.all()]
        return data


class SubjectRecord(db.Model):
    __tablename__ = "subject_records"

    id = db.Column(db.Integer, primary_key=True)
    semester_id = db.Column(db.Integer, db.ForeignKey("semester_records.id"), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    code = db.Column(db.String(20), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    credits = db.Column(db.Float, nullable=False)
    total_marks = db.Column(db.Float, default=0.0)
    max_marks = db.Column(db.Float, default=100.0)
    grade = db.Column(db.String(5), default="--")
    grade_points = db.Column(db.Float, default=0.0)
    attendance_percentage = db.Column(db.Float, default=85.0)
    components_data = db.Column(db.Text, default="{}")
    is_backlog = db.Column(db.Boolean, default=False)
    result_status = db.Column(db.String(20), default="passed") # "passed", "failed", "backlog", "in_progress"
    attempts = db.Column(db.Integer, default=1)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def is_failed(self):
        """Returns True if subject is an uncleared failed course."""
        if self.is_backlog or self.result_status in ["failed", "backlog"]:
            return True
        if self.grade in ["F", "E"] or (self.grade_points == 0.0 and self.total_marks < 40.0 and self.grade != "--"):
            return True
        return False

    def is_cleared(self):
        """Returns True if subject has been cleared with passing grade."""
        if self.grade in ["O", "A+", "A", "B+", "B", "C"] and self.grade_points > 0:
            return True
        return False

    def get_components(self):
        try:
            return json.loads(self.components_data) if self.components_data else {}
        except Exception:
            return {}

    def set_components(self, comp_dict):
        self.components_data = json.dumps(comp_dict)

    def to_dict(self):
        pct = (self.total_marks / self.max_marks * 100) if self.max_marks > 0 else 0
        return {
            "id": self.id,
            "semester_id": self.semester_id,
            "code": self.code,
            "name": self.name,
            "credits": self.credits,
            "total_marks": round(self.total_marks, 1),
            "max_marks": round(self.max_marks, 1),
            "percentage": round(pct, 1),
            "grade": self.grade,
            "grade_points": self.grade_points,
            "attendance_percentage": round(self.attendance_percentage, 1),
            "is_backlog": bool(self.is_backlog or self.is_failed()),
            "result_status": self.result_status,
            "attempts": self.attempts or 1,
            "components": self.get_components()
        }

