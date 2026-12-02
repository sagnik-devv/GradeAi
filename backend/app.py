import os
import sys
from pathlib import Path

# Ensure project root is in sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flask import Flask, jsonify, redirect, request, session
from flask_cors import CORS
from flask_migrate import Migrate

from backend.config import Config
from backend.database.db import db
from backend.models import (
    Student,
    SemesterRecord,
    SubjectRecord,
    StudyPlan,
    StudentCertification,
    StudyTask,
    AcademicGoal,
    ChatMessage,
    CareerProfile,
    Job,
    SavedJob,
    Resume,
    ResumeAnalysis,
    Company,
    CompanyRequirement,
    JobApplication
)
from backend.routes.academic_routes import academic_bp
from backend.routes.prediction_routes import prediction_bp
from backend.routes.analytics_routes import analytics_bp
from backend.routes.planner_routes import planner_bp
from backend.routes.copilot_routes import copilot_bp
from backend.routes.career_routes import career_bp
from backend.routes.job_routes import job_bp
from backend.routes.resume_routes import resume_bp
from backend.routes.eligibility_routes import eligibility_bp
from backend.routes.application_routes import application_bp
from backend.routes.voice_routes import voice_bp
from backend.routes.auth_routes import auth_bp
from backend.services.academic_service import academic_service
from backend.services.career_service import career_service
from backend.services.job_service import job_service
from backend.services.resume_service import resume_service
from backend.services.eligibility_service import eligibility_service

project_root = Path(__file__).resolve().parent.parent

def create_app(config_class=Config):
    app = Flask(
        __name__,
        static_folder=str(project_root),
        static_url_path=""
    )
    app.config.from_object(config_class)

    # Enable Cross-Origin Resource Sharing with credentials for session auth
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)

    # Initialize Database & Alembic Migrations
    db.init_app(app)
    Migrate(app, db)

    # Register API Blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(academic_bp)
    app.register_blueprint(prediction_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(planner_bp)
    app.register_blueprint(copilot_bp)
    app.register_blueprint(career_bp)
    app.register_blueprint(job_bp)
    app.register_blueprint(resume_bp)
    app.register_blueprint(eligibility_bp)
    app.register_blueprint(application_bp)
    app.register_blueprint(voice_bp)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        return jsonify({
            "status": "healthy",
            "service": "GradeWise AI Academic Backend",
            "gemini_configured": bool(Config.GEMINI_API_KEY),
            "version": "1.0.0"
        })

    @app.after_request
    def add_header(response):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
        return response

    # Frontend Static File Serving & Route Protection
    PROTECTED_HTML_PAGES = {
        "index.html",
        "sem1.html",
        "sem2.html",
        "sem3.html",
        "sem4.html",
        "copilot.html",
        "timetable.html",
        "onboarding.html",
        "profile.html",
        "career/career.html",
        "career/jobs.html",
        "career/resume.html",
        "career/eligibility.html",
        "career/applications.html",
        "career/job-details.html",
    }

    @app.before_request
    def enforce_protected_pages():
        rel_path = request.path.lstrip("/")
        if rel_path in PROTECTED_HTML_PAGES and not session.get("user_id"):
            return redirect(f"/login.html?next={rel_path}")

    @app.route("/", methods=["GET"])
    def home():
        if session.get("user_id"):
            return app.send_static_file("index.html")
        return app.send_static_file("landing.html")

    @app.route("/<path:filename>", methods=["GET"])
    def serve_static_page(filename):
        if filename in PROTECTED_HTML_PAGES and not session.get("user_id"):
            return redirect(f"/login.html?next={filename}")
        file_path = project_root / filename
        if file_path.exists() and file_path.is_file():
            return app.send_static_file(filename)
        if session.get("user_id"):
            return app.send_static_file("index.html")
        return app.send_static_file("landing.html")

    # Create tables and default student within application context
    with app.app_context():
        db.create_all()
        # Ensure schema has new columns on existing local SQLite databases
        try:
            from sqlalchemy import text
            if db.engine.dialect.name == "sqlite":
                with db.engine.connect() as conn:
                    stu_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(students)")).fetchall()]
                    if "password_hash" not in stu_cols:
                        conn.execute(text("ALTER TABLE students ADD COLUMN password_hash VARCHAR(255)"))
                    if "university" not in stu_cols:
                        conn.execute(text("ALTER TABLE students ADD COLUMN university VARCHAR(160) DEFAULT 'Lovely Professional University (LPU)'"))
                    if "degree" not in stu_cols:
                        conn.execute(text("ALTER TABLE students ADD COLUMN degree VARCHAR(120) DEFAULT 'Bachelor of Technology'"))
                    if "specialization" not in stu_cols:
                        conn.execute(text("ALTER TABLE students ADD COLUMN specialization VARCHAR(160) DEFAULT 'B.Tech (CSE - AI and ML)'"))
                    if "graduation_year" not in stu_cols:
                        conn.execute(text("ALTER TABLE students ADD COLUMN graduation_year INTEGER DEFAULT 2029"))
                    if "onboarding_completed" not in stu_cols:
                        conn.execute(text("ALTER TABLE students ADD COLUMN onboarding_completed BOOLEAN DEFAULT 0"))

                    sub_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(subject_records)")).fetchall()]
                    if "is_backlog" not in sub_cols:
                        conn.execute(text("ALTER TABLE subject_records ADD COLUMN is_backlog BOOLEAN DEFAULT 0"))
                    if "result_status" not in sub_cols:
                        conn.execute(text("ALTER TABLE subject_records ADD COLUMN result_status VARCHAR(20) DEFAULT 'passed'"))
                    if "attempts" not in sub_cols:
                        conn.execute(text("ALTER TABLE subject_records ADD COLUMN attempts INTEGER DEFAULT 1"))

                    task_cols = [row[1] for row in conn.execute(text("PRAGMA table_info(study_tasks)")).fetchall()]
                    if "task_type" not in task_cols:
                        conn.execute(text("ALTER TABLE study_tasks ADD COLUMN task_type VARCHAR(30) DEFAULT 'course'"))
                    if "is_backlog" not in task_cols:
                        conn.execute(text("ALTER TABLE study_tasks ADD COLUMN is_backlog BOOLEAN DEFAULT 0"))
                    if "is_certification" not in task_cols:
                        conn.execute(text("ALTER TABLE study_tasks ADD COLUMN is_certification BOOLEAN DEFAULT 0"))
                    if "cert_id" not in task_cols:
                        conn.execute(text("ALTER TABLE study_tasks ADD COLUMN cert_id VARCHAR(80)"))
                    if "semester_number" not in task_cols:
                        conn.execute(text("ALTER TABLE study_tasks ADD COLUMN semester_number INTEGER"))
                    conn.commit()
        except Exception as e:
            print(f"Schema column verification notice: {e}")

        # Ensure default student and career data exist
        student = academic_service.get_or_create_default_student()
        career_service.get_or_create_career_profile(student.id)
        job_service.purge_dummy_jobs()
        eligibility_service.seed_companies_if_empty()
        resume_service.get_or_create_default_resume(student.id)
        try:
            job_service.sync_initial_jooble_catalog()
        except Exception as e:
            print(f"Jooble initial sync notice: {e}")

    return app

app = create_app()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5001))
    print(f"Starting GradeWise AI Backend on port {port}...")
    app.run(host="0.0.0.0", port=port, debug=False, use_reloader=False)

