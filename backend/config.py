import os
from pathlib import Path
from dotenv import load_dotenv

# Base Directory: root of project
BASE_DIR = Path(__file__).resolve().parent.parent

# Load .env file from project root
load_dotenv(os.path.join(BASE_DIR, ".env"))

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "gradewise-ai-secure-secret-2026")
    
    # SQLite Database Path
    DB_DIR = os.path.join(BASE_DIR, "backend", "database")
    os.makedirs(DB_DIR, exist_ok=True)
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(DB_DIR, 'gradewise.db')}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Gemini AI Configuration (Academic Copilot & Timetable)
    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    GEMINI_TIMEOUT_SECONDS = int(os.getenv("GEMINI_TIMEOUT_SECONDS", "12"))
    GEMINI_MAX_RETRIES = int(os.getenv("GEMINI_MAX_RETRIES", "2"))

    # Resume Builder Dedicated Gemini AI Configuration (Independent Service)
    RESUME_GEMINI_API_KEY = os.getenv("RESUME_GEMINI_API_KEY") or os.getenv("GEMINI_API_KEY", "")
    RESUME_GEMINI_MODEL = os.getenv("RESUME_GEMINI_MODEL", "gemini-3.5-flash-lite")
    RESUME_GEMINI_TIMEOUT_SECONDS = int(os.getenv("RESUME_GEMINI_TIMEOUT_SECONDS", "15"))
    RESUME_GEMINI_MAX_RETRIES = int(os.getenv("RESUME_GEMINI_MAX_RETRIES", "2"))

    # Jooble Job API Configuration
    JOOBLE_API_KEY = os.getenv("JOOBLE_API_KEY", "48a62415-0c56-457a-8cfe-8ff7c8622d29")
    JOOBLE_API_URL = os.getenv("JOOBLE_API_URL", f"https://in.jooble.org/api/{JOOBLE_API_KEY}")
    
    # Machine Learning Model Paths
    ML_MODEL_DIR = os.path.join(BASE_DIR, "backend", "ml", "saved_models")
    os.makedirs(ML_MODEL_DIR, exist_ok=True)
    SGPA_MODEL_PATH = os.path.join(ML_MODEL_DIR, "sgpa_linear_regression.joblib")
    CLUSTERING_MODEL_PATH = os.path.join(ML_MODEL_DIR, "kmeans_clustering.joblib")

