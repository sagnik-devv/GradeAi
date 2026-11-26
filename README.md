# GradeWise AI

**GradeWise AI** is an AI-powered academic, study-planning, and career-readiness platform built for engineering students.

🌐 **Live App:** https://gradeai-production-c4c098f5.up.railway.app

---

## Features

- **SGPA & CGPA Calculators (`index.html`, `sem1.html`–`sem4.html`)** — Subject-wise credit and grade tracking across semesters with PDF report export.
- **AI Academic Copilot (`copilot.html`)** — Powered by Google Gemini (`google-genai`) for academic guidance, SGPA forecasting (scikit-learn), and subject clustering.
- **Smart Weekly Study Timetable (`timetable.html`)** — Adaptive 7-day study schedule that balances active semester courses, backlog recovery, and selected certifications within daily hour caps (3h/day Mon–Fri, 6h/day Sat–Sun).
- **Career & Placement Hub (`career/`)**
  - **Job & Internship Finder (`career/jobs.html`)** — Live job listings powered by the Jooble API.
  - **AI Resume Builder & Optimizer (`career/resume.html`)** — Independent Gemini-powered section enhancement, full resume curation, ATS compatibility scoring, live preview across 3 templates, and selectable A4 vector PDF export via ReportLab.
  - **Placement Eligibility Checker (`career/eligibility.html`)** — Company-by-company eligibility evaluation against verified academic records.
  - **Applications Tracker (`career/applications.html`)** — Track saved jobs and placement application statuses.

---

## Tech Stack

- **Frontend:** HTML5, CSS3, Vanilla JavaScript, Font Awesome
- **Backend:** Python 3.12, Flask, Flask-SQLAlchemy, Flask-CORS, Gunicorn
- **AI & ML:** Google Gemini API (`google-genai`), scikit-learn, pandas, numpy
- **PDF Generation:** ReportLab
- **Deployment:** Docker (`Dockerfile`), Railway (`railway.json`)

---

## Local Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/sagnik-devv/GradeAi.git
   cd GradeAi
   ```

2. **Configure environment variables**
   ```bash
   cp .env.example .env
   ```
   Set the required keys in `.env`:
   - `GEMINI_API_KEY` — Gemini API key for Academic Copilot & Timetable
   - `RESUME_GEMINI_API_KEY` — Dedicated Gemini API key for the AI Resume Builder
   - `RESUME_GEMINI_MODEL` — Supported Gemini model ID (e.g. `gemini-2.0-flash-lite`)
   - `JOOBLE_API_KEY` — Jooble API key for live job search
   - `PORT` — Server port (defaults to `5001`)

3. **Install dependencies & run**
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r backend/requirements.txt
   PYTHONPATH=. python3 -m backend.app
   ```

4. **Open in browser**
   Visit `http://127.0.0.1:5001/index.html` (or check `/api/health`).

---

## Deployment (Railway)

The repository includes a production `Dockerfile` (Python 3.12 + Gunicorn), `.dockerignore`, and `railway.json` configured with `/api/health` healthchecks:

```bash
railway up --detach
```
