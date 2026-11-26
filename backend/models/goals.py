from datetime import datetime
from backend.database.db import db

class AcademicGoal(db.Model):
    __tablename__ = "academic_goals"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    target_cgpa = db.Column(db.Float, default=9.0)
    target_sgpa = db.Column(db.Float, default=9.38)
    target_semester = db.Column(db.Integer, default=2)
    strategy_notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "target_cgpa": round(self.target_cgpa, 2),
            "target_sgpa": round(self.target_sgpa, 2),
            "target_semester": self.target_semester,
            "strategy_notes": self.strategy_notes,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

