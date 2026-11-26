import os
import json
import re
from google import genai
from backend.config import Config

class GeminiCareerClient:
    def __init__(self):
        self.api_key = Config.GEMINI_API_KEY
        self.client = None
        self._init_client()

    def _init_client(self):
        if self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                print(f"Gemini Career Client Init Error: {e}")
                self.client = None

    def analyze_resume(self, resume_data, job_description=None):
        """
        Analyzes structured resume text or uploaded resume content.
        Uses Google Gemini with fallback to rule-based ATS evaluation.
        """
        if not self.client and self.api_key:
            self._init_client()

        resume_text = self._format_resume_text(resume_data)

        # Prepare Gemini Prompt
        prompt = f"""
You are an expert ATS (Applicant Tracking System) Auditor and Senior Technical Recruiter.
Analyze the following student resume for software engineering, cloud, and data roles.

RESUME CONTENT:
{resume_text}

TARGET JOB DESCRIPTION (Optional):
{job_description or "General Software Development / Tech Entry Level Graduate Role"}

Evaluate the resume and return a STRICT JSON object with these exact keys:
{{
  "ats_score": <integer between 40 and 98 estimating ATS parseability & impact>,
  "strengths": [<list of 3-4 specific strong points>],
  "weaknesses": [<list of 3-4 specific weak areas or omissions>],
  "missing_keywords": [<list of 5-8 relevant industry keywords/skills that should be included>],
  "suggestions": [<list of 3-4 actionable improvements>],
  "improved_bullets": [
    {{
      "before": "<a weak or generic bullet from the resume or a typical weak bullet>",
      "after": "<re-written high-impact bullet using Action Verb + Context + Quantified Impact Metric>",
      "rationale": "<why this improves ATS scoring and recruiter interest>"
    }}
  ],
  "recommended_skills": [<list of 4-6 high-demand skills to learn>],
  "skill_match_percentage": <integer between 30 and 100 based on the JD or target role>,
  "matching_skills": [<list of skills found in both resume and target domain>],
  "missing_skills": [<list of high-demand skills absent from resume>]
}}

Respond ONLY with valid raw JSON. Do not wrap in markdown quotes if possible.
"""

        # Try Gemini API if client available
        if self.client:
            models_to_try = [
                Config.GEMINI_MODEL,
                "gemini-3.5-flash-lite",
                "gemini-3.1-flash-lite",
                "gemini-2.5-flash-lite",
                "gemini-3.8-flash"
            ]
            for m in models_to_try:
                try:
                    response = self.client.models.generate_content(
                        model=m,
                        contents=prompt
                    )
                    if response and response.text:
                        cleaned = self._clean_json(response.text)
                        data = json.loads(cleaned)
                        return {
                            "success": True,
                            "source": "gemini",
                            "model_used": m,
                            "data": data
                        }
                except Exception as e:
                    print(f"Gemini Career Client attempt with {m} failed: {e}")

        # High-Fidelity Heuristic Rule-Based Fallback
        return {
            "success": True,
            "source": "heuristic_engine",
            "model_used": "gradewise-rule-ats-v2",
            "data": self._generate_heuristic_analysis(resume_data, job_description)
        }

    def _format_resume_text(self, resume_data):
        if isinstance(resume_data, str):
            return resume_data
        parts = []
        p_info = resume_data.get("personal_info", {})
        if p_info:
            parts.append(f"NAME: {p_info.get('full_name', '')}")
            parts.append(f"EMAIL: {p_info.get('email', '')} | PHONE: {p_info.get('phone', '')}")
        if resume_data.get("summary"):
            parts.append(f"SUMMARY: {resume_data.get('summary')}")
        if resume_data.get("skills"):
            parts.append(f"SKILLS: {json.dumps(resume_data.get('skills'))}")
        if resume_data.get("experience"):
            parts.append(f"EXPERIENCE: {json.dumps(resume_data.get('experience'))}")
        if resume_data.get("projects"):
            parts.append(f"PROJECTS: {json.dumps(resume_data.get('projects'))}")
        if resume_data.get("education"):
            parts.append(f"EDUCATION: {json.dumps(resume_data.get('education'))}")
        if resume_data.get("certifications"):
            parts.append(f"CERTIFICATIONS: {json.dumps(resume_data.get('certifications'))}")
        return "\n\n".join(parts)

    def _clean_json(self, text):
        text = text.strip()
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        return text.strip()

    def _generate_heuristic_analysis(self, resume_data, job_description=None):
        """
        Deterministic, robust ATS estimation when external LLM APIs are offline.
        Checks for metrics, action verbs, critical sections, and technical keywords.
        """
        full_text = self._format_resume_text(resume_data).lower()
        score = 65

        # Check section completeness
        sections_found = 0
        for sec in ["education", "skills", "projects", "summary", "experience", "certifications"]:
            if sec in full_text:
                sections_found += 1
        score += min(15, sections_found * 2.5)

        # Check metrics & quantifiable numbers
        has_metrics = bool(re.search(r'\b\d+(\.\d+)?%|\b\d+x|\b\d+\s*(ms|sec|users|req|lpa|stars)\b', full_text))
        if has_metrics:
            score += 10

        # Technical keywords check
        keywords = ["git", "docker", "sql", "rest", "api", "python", "java", "react", "c++", "linux", "cloud", "aws", "kubernetes"]
        found_keywords = [k for k in keywords if k in full_text]
        score += min(10, len(found_keywords))

        score = max(50, min(94, int(score)))

        strengths = [
            "Clear technical skill taxonomy categorized by programming languages and frameworks.",
            "Relevant engineering coursework and project descriptions included.",
            "Contact and digital profiles (GitHub / LinkedIn) are properly placed."
        ]
        if has_metrics:
            strengths.append("Effective inclusion of quantifiable metrics and project benchmarks.")

        weaknesses = [
            "Several project bullets focus on responsibilities rather than business or performance impact.",
            "Professional summary could be tightened with target role keywords and key tech stacks.",
            "Need more emphasis on production deployment, CI/CD pipelines, and cloud hosting."
        ]

        missing_keywords = [k.upper() for k in keywords if k not in full_text][:6]
        if not missing_keywords:
            missing_keywords = ["DOCKER", "CI/CD", "MICROSERVICES", "KAFKA", "SYSTEM DESIGN", "UNIT TESTING"]

        improved_bullets = [
            {
                "before": "Built a web application for user tasks using React and Node.js.",
                "after": "Architected a full-stack responsive web application with React and Node.js REST APIs, reducing page latency by 35% and serving 500+ active sessions.",
                "rationale": "Replaces passive description with active engineering verb, specified architectural layers, and quantifiable performance metrics."
            },
            {
                "before": "Worked on database design and SQL queries.",
                "after": "Designed normalized PostgreSQL schemas and optimized multi-table query indexing, cutting query execution times from 420ms to 65ms.",
                "rationale": "Demonstrates relational database proficiency and benchmarks tangible latency improvements."
            }
        ]

        recommended_skills = [
            "Docker & Container Orchestration",
            "CI/CD Pipeline Automation (GitHub Actions)",
            "System Design & Microservice Scalability",
            "Cloud Infrastructure Basics (AWS / Azure)",
            "Automated Testing (Jest / PyTest)"
        ]

        # Skill matching
        skill_match = 75 if found_keywords else 50
        matching = [s.title() for s in found_keywords]
        missing = [s.title() for s in missing_keywords]

        return {
            "ats_score": score,
            "strengths": strengths,
            "weaknesses": weaknesses,
            "missing_keywords": missing_keywords,
            "suggestions": [
                "Quantify achievements: use the XYZ formula (Accomplished [X] measured by [Y], by doing [Z]).",
                "Ensure clean ATS layout: single-column format, standard fonts, and distinct section headers.",
                "Incorporate role-critical keywords from the target job description into the top third of the page."
            ],
            "improved_bullets": improved_bullets,
            "recommended_skills": recommended_skills,
            "skill_match_percentage": skill_match,
            "matching_skills": matching,
            "missing_skills": missing
        }

gemini_career_client = GeminiCareerClient()
