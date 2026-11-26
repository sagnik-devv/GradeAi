# GradeAi

GradeWise AI — an intelligent academic platform for LPU students.

## Features
- SGPA / CGPA Calculator (Semester 1–4)
- AI Academic Copilot powered by Google Gemini
- Smart Weekly Study Timetable with adaptive scheduling
- Career & Placement Hub (Jobs, Resume Builder, Eligibility Checker, Application Tracker)
- AI Resume Builder with ATS scoring and PDF export

## Stack
- Frontend: HTML, CSS, Vanilla JS
- Backend: Python / Flask
- AI: Google Gemini API (`google-genai`)

## Setup
1. Copy `.env.example` to `.env` and set your `GEMINI_API_KEY`.
2. `cd backend && pip install -r requirements.txt`
3. `python app.py`
4. Open `index.html` in your browser or navigate to `http://127.0.0.1:5001`.
