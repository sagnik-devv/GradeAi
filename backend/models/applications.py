from datetime import datetime
from backend.database.db import db

class JobApplication(db.Model):
    __tablename__ = "job_applications"

    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("students.id"), nullable=False)
    job_id = db.Column(db.Integer, db.ForeignKey("jobs.id"), nullable=True) # Optional link to Job table
    company_name = db.Column(db.String(120), nullable=False)
    job_title = db.Column(db.String(160), nullable=False)
    status = db.Column(db.String(60), default="Applied") # Saved, Applied, Assessment Pending, Assessment Completed, Interview Scheduled, Shortlisted, Rejected, Selected, Offer Received
    applied_date = db.Column(db.String(40), default="")
    deadline = db.Column(db.String(40), default="")
    interview_date = db.Column(db.String(40), default="")
    salary_offered = db.Column(db.String(60), default="")
    location = db.Column(db.String(120), default="")
    recruiter_contact = db.Column(db.String(255), default="")
    notes = db.Column(db.Text, default="")
    resume_id = db.Column(db.Integer, db.ForeignKey("resumes.id"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    job = db.relationship("Job", backref="applications")
    resume = db.relationship("Resume", backref="applications")

    def to_dict(self):
        return {
            "id": self.id,
            "student_id": self.student_id,
            "job_id": self.job_id,
            "company_name": self.company_name,
            "job_title": self.job_title,
            "status": self.status,
            "applied_date": self.applied_date or "",
            "deadline": self.deadline or "",
            "interview_date": self.interview_date or "",
            "salary_offered": self.salary_offered or "",
            "location": self.location or "",
            "recruiter_contact": self.recruiter_contact or "",
            "notes": self.notes or "",
            "resume_id": self.resume_id,
            "resume_title": self.resume.title if self.resume else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
