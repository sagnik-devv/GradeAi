import os
from datetime import timedelta
from pathlib import Path
from dotenv import load_dotenv

# Base Directory: root of project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file from project root
load_dotenv(os.path.join(BASE_DIR, ".env"))


def _resolve_database_uri() -> str:
    raw_url = os.getenv("DATABASE_URL", "").strip()
    if raw_url:
        # Normalize legacy postgres:// scheme for SQLAlchemy 2.x
        if raw_url.startswith("postgres://"):
            raw_url = "postgresql://" + raw_url[len("postgres://"):]
        return raw_url

    # Local SQLite fallback when DATABASE_URL is not set
    db_dir = os.path.join(BASE_DIR, "backend", "database")
    os.makedirs(db_dir, exist_ok=True)
    return f"sqlite:///{os.path.join(db_dir, 'gradewise.db')}"


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "gradewise-ai-secure-secret-2026")

    # Centralized Database Configuration (PostgreSQL primary via DATABASE_URL, SQLite local fallback)
    DB_DIR = os.path.join(BASE_DIR, "backend", "database")
    os.makedirs(DB_DIR, exist_ok=True)
    SQLALCHEMY_DATABASE_URI = _resolve_database_uri()
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
    }

    # Secure Session Configuration
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.getenv("FLASK_ENV") == "production"
    PERMANENT_SESSION_LIFETIME = timedelta(days=7)

    # Gemini AI Configuration (Gradebudy & Timetable)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    GEMINI_TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", "12"))
    GEMINI_MAX_RETRIES = int(os.getenv("GEMINI_MAX_RETRIES", "2"))

    # GradeWise Voice Configuration
    VOICE_MAX_AUDIO_BYTES = int(os.getenv("VOICE_MAX_AUDIO_BYTES", str(8 * 1024 * 1024)))
    VOICE_RATE_LIMIT_PER_MIN = int(os.getenv("VOICE_RATE_LIMIT_PER_MIN", "20"))
    VOICE_TIMEOUT_SECONDS = int(os.getenv("VOICE_TIMEOUT_SECONDS", "15"))

    # Resume Builder Dedicated Gemini AI Configuration (Independent Service)
    RESUME_GEMINI_API_KEY = os.getenv("RESUME_GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY", "")
    RESUME_GEMINI_MODEL = os.getenv("RESUME_GEMINI_MODEL", "gemini-3.5-flash-lite")
    RESUME_GEMINI_TIMEOUT_SECONDS = int(os.getenv("RESUME_GEMINI_TIMEOUT_SECONDS", "15"))
    RESUME_GEMINI_MAX_RETRIES = int(os.getenv("RESUME_GEMINI_MAX_RETRIES", "2"))

    # Jooble Job API Configuration
    JOOBLE_API_KEY = os.getenv("JOOBLE_API_KEY", "1332dc24-bfdb-4ddd-8508-91e233c4e6fe")
    JOOBLE_API_URL = os.getenv("JOOBLE_API_URL", f"https://jooble.org/api/{JOOBLE_API_KEY}")

    # Machine Learning Model Paths
    ML_MODEL_DIR = os.path.join(BASE_DIR, "backend", "ml", "saved_models")
    os.makedirs(ML_MODEL_DIR, exist_ok=True)
    SGPA_MODEL_PATH = os.path.join(ML_MODEL_DIR, "sgpa_linear_regression.joblib")
    CLUSTERING_MODEL_PATH = os.path.join(ML_MODEL_DIR, "kmeans_clustering.joblib")
