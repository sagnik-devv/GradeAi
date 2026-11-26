from datetime import datetime
from backend.database.db import db

class Student(db.Model):
    __tablename__ = "students"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, default="Student")
    email = db.Column(db.String(120), unique=True, nullable=True)
    program = db.Column(db.String(120), default="B.Tech (CSE - AI and ML)")
    admission_year = db.Column(db.Integer, default=2025)
    current_semester = db.Column(db.Integer, default=3)
    career_role = db.Column(db.String(120), default="Full Stack Software Engineer")
    current_cgpa = db.Column(db.Float, default=0.0)
    target_cgpa = db.Column(db.Float, default=9.0)
    daily_queries_used = db.Column(db.Integer, default=0)
    last_query_date = db.Column(db.String(20), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    semesters = db.relationship("SemesterRecord", backref="student", cascade="all, delete-orphan", lazy="dynamic")
    subjects = db.relationship("SubjectRecord", backref="student", cascade="all, delete-orphan", lazy="dynamic")
    study_plans = db.relationship("StudyPlan", backref="student", cascade="all, delete-orphan", lazy="dynamic")
    tasks = db.relationship("StudyTask", backref="student", cascade="all, delete-orphan", lazy="dynamic")
    certifications = db.relationship("StudentCertification", backref="student", cascade="all, delete-orphan", lazy="dynamic")
    goals = db.relationship("AcademicGoal", backref="student", cascade="all, delete-orphan", lazy="dynamic")
    chat_messages = db.relationship("ChatMessage", backref="student", cascade="all, delete-orphan", lazy="dynamic")

    def to_dict(self):
        from datetime import datetime
        DAILY_LIMIT = 3
        today_str = datetime.utcnow().strftime("%Y-%m-%d")
        queries_used = (self.daily_queries_used or 0) if self.last_query_date == today_str else 0
        return {
            "id": self.id,
            "name": self.name,
            "email": self.email,
            "program": self.program,
            "admission_year": self.admission_year,
            "current_semester": self.current_semester,
            "career_role": self.career_role,
            "current_cgpa": round(self.current_cgpa, 2),
            "target_cgpa": round(self.target_cgpa, 2),
            "daily_queries_used": queries_used,
            "daily_limit": DAILY_LIMIT,
            "tokens_left": max(0, DAILY_LIMIT - queries_used),
            "created_at": self.created_at.isoformat() if self.created_at else None
        }

