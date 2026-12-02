from datetime import datetime
from backend.database.db import db
from backend.models.applications import JobApplication
from backend.models.jobs import Job
from backend.models.resume import Resume

APPLICATION_STAGES = [
    "Saved",
    "Applied",
    "Assessment Pending",
    "Assessment Completed",
    "Interview Scheduled",
    "Shortlisted",
    "Rejected",
    "Selected",
    "Offer Received"
]

class ApplicationService:
    @classmethod
    def list_applications(cls, student_id, status=None):
        q = JobApplication.query.filter_by(student_id=student_id)
        if status and status.lower() != "all":
            q = q.filter(JobApplication.status.ilike(status))
        apps = q.order_by(JobApplication.updated_at.desc()).all()
        return [a.to_dict() for a in apps]

    @classmethod
    def get_application(cls, app_id, student_id):
        return JobApplication.query.filter_by(id=app_id, student_id=student_id).first()

    @classmethod
    def create_application(cls, student_id, data):
        job_id = data.get("job_id")
        company_name = (data.get("company_name") or data.get("company") or "").strip()
        job_title = (data.get("job_title") or data.get("role") or data.get("position") or "").strip()

        # If job_id is provided and titles are missing, populate from Job record
        if job_id and (not company_name or not job_title):
            job = Job.query.get(job_id)
            if job:
                company_name = company_name or job.company_name
                job_title = job_title or job.title

        if not company_name or not job_title:
            return None, "Company name and job title are required."

        app = JobApplication(
            student_id=student_id,
            job_id=job_id,
            company_name=company_name,
            job_title=job_title,
            status=data.get("status", "Applied"),
            applied_date=data.get("applied_date", datetime.utcnow().strftime("%Y-%m-%d")),
            deadline=data.get("deadline", ""),
            interview_date=data.get("interview_date", ""),
            salary_offered=data.get("salary_offered", ""),
            location=data.get("location", ""),
            recruiter_contact=data.get("recruiter_contact", ""),
            notes=data.get("notes", ""),
            resume_id=data.get("resume_id")
        )
        db.session.add(app)
        db.session.commit()
        return app, None

    @classmethod
    def update_application(cls, app_id, student_id, data):
        app = cls.get_application(app_id, student_id)
        if not app:
            return None, "Application not found"

        for field in ["company_name", "job_title", "status", "applied_date", "deadline", "interview_date", "salary_offered", "location", "recruiter_contact", "notes", "resume_id"]:
            if field in data:
                setattr(app, field, data[field])

        app.updated_at = datetime.utcnow()
        db.session.commit()
        return app, None

    @classmethod
    def update_status(cls, app_id, student_id, new_status):
        app = cls.get_application(app_id, student_id)
        if not app:
            return None, "Application not found"

        if new_status not in APPLICATION_STAGES:
            return None, f"Invalid status: {new_status}"

        app.status = new_status
        app.updated_at = datetime.utcnow()
        db.session.commit()
        return app, None

    @classmethod
    def delete_application(cls, app_id, student_id):
        app = cls.get_application(app_id, student_id)
        if not app:
            return False, "Application not found"
        db.session.delete(app)
        db.session.commit()
        return True, "Application removed"

    @classmethod
    def get_analytics(cls, student_id):
        apps = JobApplication.query.filter_by(student_id=student_id).all()
        total = len(apps)

        stage_counts = {stage: 0 for stage in APPLICATION_STAGES}
        for a in apps:
            if a.status in stage_counts:
                stage_counts[a.status] += 1
            else:
                stage_counts["Applied"] += 1

        interviews = stage_counts["Interview Scheduled"]
        shortlisted = stage_counts["Shortlisted"] + stage_counts["Selected"] + stage_counts["Offer Received"]
        offers = stage_counts["Offer Received"] + stage_counts["Selected"]
        rejected = stage_counts["Rejected"]
        in_progress = total - (offers + rejected + stage_counts["Saved"])

        shortlist_rate = round((shortlisted / total * 100), 1) if total > 0 else 0.0
        offer_rate = round((offers / total * 100), 1) if total > 0 else 0.0

        return {
            "total_applications": total,
            "in_progress": max(0, in_progress),
            "interviews_scheduled": interviews,
            "shortlisted_count": shortlisted,
            "offers_received": offers,
            "rejected_count": rejected,
            "shortlist_rate": shortlist_rate,
            "offer_rate": offer_rate,
            "pipeline_by_stage": stage_counts
        }

application_service = ApplicationService()
