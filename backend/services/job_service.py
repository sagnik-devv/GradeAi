import json
from datetime import datetime
from backend.database.db import db
from backend.models.jobs import Job, SavedJob
from backend.models.student import Student

class JobService:
    CORE_JOOBLE_QUERIES = [
        "Software Engineer",
        "Frontend Developer",
        "Backend Developer",
        "Full Stack Developer",
        "Machine Learning Engineer",
        "Data Analyst",
        "DevOps Engineer",
        "Cloud Engineer",
        "Cybersecurity",
        "Software Engineering Intern"
    ]

    @classmethod
    def purge_dummy_jobs(cls):
        """Permanently purges any dummy or non-Jooble mock jobs from the database."""
        try:
            dummy_jobs = Job.query.filter(
                (~Job.job_id.startswith("JOOBLE-")) | (Job.is_demo == True)
            ).all()
            if dummy_jobs:
                dummy_ids = [j.id for j in dummy_jobs]
                SavedJob.query.filter(SavedJob.job_id.in_(dummy_ids)).delete(synchronize_session=False)
                for j in dummy_jobs:
                    db.session.delete(j)
                db.session.commit()
                print(f"[JobService] Successfully purged {len(dummy_jobs)} dummy job records from SQLite.")
        except Exception as e:
            db.session.rollback()
            print(f"[JobService] Notice during dummy purge: {e}")

    @classmethod
    def sync_initial_jooble_catalog(cls, force=False):
        """Fetches authentic, live tech jobs strictly from Jooble across core domains."""
        cls.purge_dummy_jobs()

        existing_jooble_count = Job.query.filter(
            Job.job_id.startswith("JOOBLE-"),
            Job.is_demo == False
        ).count()
        if existing_jooble_count >= 15 and not force:
            return existing_jooble_count

        total_added = 0
        for q in cls.CORE_JOOBLE_QUERIES:
            try:
                added, _ = cls.sync_jooble_jobs(query=q, location="India", limit=12)
                total_added += added
            except Exception as e:
                print(f"[JobService] Error syncing Jooble query '{q}': {e}")

        print(f"[JobService] Live Jooble sync complete: indexed {total_added} authentic real jobs.")
        return Job.query.filter(Job.job_id.startswith("JOOBLE-")).count()

    @classmethod
    def ensure_jooble_jobs_loaded(cls):
        """Guarantees authentic Jooble jobs are present in SQLite and no dummy records exist."""
        cls.purge_dummy_jobs()
        jooble_count = Job.query.filter(
            Job.job_id.startswith("JOOBLE-"),
            Job.is_demo == False
        ).count()
        if jooble_count == 0:
            cls.sync_initial_jooble_catalog()

    @classmethod
    def seed_jobs_if_empty(cls):
        """Legacy hook preserved for compatibility; strictly redirects to Jooble loader."""
        cls.ensure_jooble_jobs_loaded()

    @classmethod
    def list_jobs(cls, query=None, category=None, location=None, work_mode=None, employment_type=None, experience_level=None, page=1, per_page=12, student_id=None):
        cls.ensure_jooble_jobs_loaded()
        q = Job.query.filter(
            Job.job_id.startswith("JOOBLE-"),
            Job.is_demo == False
        )

        if category and category.lower() != "all":
            cat_lower = category.lower()
            if "cloud" in cat_lower or "devops" in cat_lower:
                q = q.filter((Job.category.ilike("%Cloud%")) | (Job.category.ilike("%DevOps%")))
            elif "intern" in cat_lower:
                q = q.filter((Job.category.ilike("%Intern%")) | (Job.employment_type.ilike("%Intern%")))
            elif "ai" in cat_lower or "ml" in cat_lower or "machine learning" in cat_lower:
                q = q.filter((Job.category.ilike("%AI%")) | (Job.category.ilike("%ML%")) | (Job.category.ilike("%Machine Learning%")))
            elif "sde" in cat_lower or "software development" in cat_lower or "software engineer" in cat_lower:
                q = q.filter((Job.category.ilike("%Software%")) | (Job.category.ilike("%SDE%")))
            elif "data" in cat_lower:
                q = q.filter(Job.category.ilike("%Data%"))
            elif "cyber" in cat_lower or "security" in cat_lower:
                q = q.filter((Job.category.ilike("%Security%")) | (Job.category.ilike("%Cyber%")))
            else:
                q = q.filter(Job.category.ilike(f"%{category}%"))

        if query:
            search = f"%{query}%"
            q = q.filter(
                (Job.title.ilike(search)) |
                (Job.company_name.ilike(search)) |
                (Job.skills.ilike(search)) |
                (Job.description.ilike(search))
            )

        if location and location.lower() != "all":
            q = q.filter(Job.location.ilike(f"%{location}%"))

        if work_mode and work_mode.lower() != "all":
            q = q.filter(Job.work_mode.ilike(f"%{work_mode}%"))

        if employment_type and employment_type.lower() != "all":
            q = q.filter(Job.employment_type.ilike(f"%{employment_type}%"))

        if experience_level and experience_level.lower() != "all":
            q = q.filter(Job.experience_level.ilike(f"%{experience_level}%"))

        total_count = q.count()
        pagination = q.order_by(Job.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
        jobs = pagination.items

        # Fetch saved job IDs for this student
        saved_job_ids = set()
        student_cgpa = 0.0
        if student_id:
            from backend.services.academic_service import academic_service
            student_cgpa = academic_service.get_student_cgpa(student_id)
            saved_records = SavedJob.query.filter_by(student_id=student_id).all()
            saved_job_ids = {r.job_id for r in saved_records}
            student = Student.query.get(student_id)
            if student and student.current_cgpa:
                student_cgpa = student.current_cgpa

        results = []
        for j in jobs:
            d = j.to_dict()
            d["is_saved"] = (j.id in saved_job_ids)
            # Add instant eligibility summary
            d["is_cgpa_eligible"] = (student_cgpa >= j.min_cgpa)
            d["cgpa_gap"] = max(0.0, round(j.min_cgpa - student_cgpa, 2))
            results.append(d)

        return {
            "jobs": results,
            "total": total_count,
            "page": page,
            "per_page": per_page,
            "pages": pagination.pages,
            "has_next": pagination.has_next,
            "has_prev": pagination.has_prev
        }

    @classmethod
    def get_job_by_id(cls, job_id, student_id=None):
        cls.ensure_jooble_jobs_loaded()
        job = Job.query.filter(
            ((Job.id == job_id) | (Job.job_id == str(job_id))),
            Job.job_id.startswith("JOOBLE-"),
            Job.is_demo == False
        ).first()
        if not job:
            return None

        d = job.to_dict()
        if student_id:
            saved = SavedJob.query.filter_by(student_id=student_id, job_id=job.id).first()
            d["is_saved"] = (saved is not None)
            student = Student.query.get(student_id)
            if student:
                from backend.services.academic_service import academic_service
                cgpa = academic_service.get_student_cgpa(student.id)
                d["student_cgpa"] = cgpa
                d["is_cgpa_eligible"] = (cgpa >= job.min_cgpa)
                d["cgpa_gap"] = max(0.0, round(job.min_cgpa - cgpa, 2))
        return d

    @classmethod
    def get_recommended_jobs(cls, student_id, limit=4):
        cls.ensure_jooble_jobs_loaded()
        student = Student.query.get(student_id)
        role = student.career_role if student and student.career_role else "Software Engineer"
        from backend.services.academic_service import academic_service
        cgpa = academic_service.get_student_cgpa(student.id) if student else 0.0

        # Map role keywords
        role_map = {
            "Cloud & DevOps Engineer": ["DevOps", "Cloud", "SRE", "Infrastructure"],
            "Full Stack Software Engineer": ["Full Stack", "Software", "Frontend", "Backend"],
            "AI & Machine Learning Engineer": ["AI", "Machine Learning", "Data"],
            "Data Scientist / Data Analyst": ["Data", "Analyst", "Scientist"],
            "Cybersecurity Analyst": ["Cybersecurity", "Security", "Network"]
        }
        keywords = role_map.get(role, ["Software"])

        matched = []
        for kw in keywords:
            found = Job.query.filter(
                Job.job_id.startswith("JOOBLE-"),
                Job.is_demo == False,
                (Job.category.ilike(f"%{kw}%")) | (Job.title.ilike(f"%{kw}%"))
            ).all()
            for j in found:
                if j not in matched:
                    matched.append(j)

        if len(matched) < limit:
            remaining = Job.query.filter(
                Job.job_id.startswith("JOOBLE-"),
                Job.is_demo == False,
                ~Job.id.in_([j.id for j in matched])
            ).limit(limit - len(matched)).all()
            matched.extend(remaining)

        saved_ids = set()
        if student_id:
            saved_records = SavedJob.query.filter_by(student_id=student_id).all()
            saved_ids = {r.job_id for r in saved_records}

        results = []
        for j in matched[:limit]:
            d = j.to_dict()
            d["is_saved"] = (j.id in saved_ids)
            d["is_cgpa_eligible"] = (cgpa >= j.min_cgpa)
            results.append(d)
        return results

    @classmethod
    def bookmark_job(cls, student_id, job_id):
        cls.ensure_jooble_jobs_loaded()
        job = Job.query.filter(
            ((Job.id == job_id) | (Job.job_id == str(job_id))),
            Job.job_id.startswith("JOOBLE-"),
            Job.is_demo == False
        ).first()
        if not job:
            return False, "Job not found"

        existing = SavedJob.query.filter_by(student_id=student_id, job_id=job.id).first()
        if existing:
            return True, "Job is already bookmarked"

        saved = SavedJob(student_id=student_id, job_id=job.id)
        db.session.add(saved)
        db.session.commit()
        return True, "Job saved successfully"

    @classmethod
    def unbookmark_job(cls, student_id, job_id):
        job = Job.query.filter((Job.id == job_id) | (Job.job_id == str(job_id))).first()
        if not job:
            return False, "Job not found"

        SavedJob.query.filter_by(student_id=student_id, job_id=job.id).delete()
        db.session.commit()
        return True, "Job removed from saved list"

    @classmethod
    def get_saved_jobs(cls, student_id):
        records = SavedJob.query.filter_by(student_id=student_id).order_by(SavedJob.saved_at.desc()).all()
        return [r.to_dict() for r in records if r.job]

    @classmethod
    def sync_jooble_jobs(cls, query=None, category=None, location="India", limit=20):
        """Fetches live real-time tech jobs via Jooble API and cleanly stores them in SQLite."""
        from backend.integrations.job_providers.jooble_provider import jooble_provider
        live_jobs = jooble_provider.fetch_jobs(query=query, category=category, location=location, limit=limit)
        
        new_added = 0
        persisted = []
        for item in live_jobs:
            existing = Job.query.filter_by(job_id=item["job_id"]).first()
            if not existing:
                job = Job(
                    job_id=item["job_id"],
                    company_name=item["company_name"],
                    company_logo=item.get("company_logo", ""),
                    title=item["title"],
                    category=item["category"],
                    description=item["description"],
                    responsibilities=json.dumps(item.get("responsibilities", [])),
                    qualifications=json.dumps(item.get("qualifications", [])),
                    location=item.get("location", "India"),
                    work_mode=item.get("work_mode", "On-site"),
                    employment_type=item.get("employment_type", "Full-time"),
                    experience_level=item.get("experience_level", "Entry Level / Campus Eligible"),
                    salary_range=item.get("salary_range", "Competitive"),
                    stipend=item.get("stipend", ""),
                    skills=json.dumps(item.get("skills", [])),
                    min_cgpa=float(item.get("min_cgpa", 6.5)),
                    max_active_backlogs=int(item.get("max_active_backlogs", 0)),
                    eligible_branches=json.dumps(item.get("eligible_branches", ["CSE", "IT"])),
                    eligible_degrees=json.dumps(item.get("eligible_degrees", ["B.Tech"])),
                    application_deadline=item.get("application_deadline", "Open until filled"),
                    source_url=item.get("source_url", ""),
                    is_verified=True,
                    is_demo=False,
                    posted_date=item.get("posted_date", datetime.utcnow().strftime("%Y-%m-%d"))
                )
                db.session.add(job)
                new_added += 1
                persisted.append(job)
            else:
                persisted.append(existing)

        if new_added > 0:
            db.session.commit()

        return new_added, [j.to_dict() for j in persisted]

job_service = JobService()
