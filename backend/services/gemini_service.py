import os
import time
import logging
from google import genai
from backend.config import Config

logger = logging.getLogger("GradeWise.Gemini")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

class GeminiService:
    VALID_MODELS = [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite",
        "gemini-3.8-flash",
        "gemini-3.7-flash"
    ]

    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "") or Config.GEMINI_API_KEY
        self.client = None
        self._init_client()

    def _init_client(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "") or Config.GEMINI_API_KEY
        if self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception as e:
                logger.error(f"Gemini client initialization failed: {type(e).__name__} - {e}")
                self.client = None
        else:
            self.client = None

    def check_connection(self):
        """
        Gemini connection health-check endpoint helper.
        Tests API key existence and sends a lightweight probe.
        Never exposes the API key.
        """
        if not self.api_key:
            return {
                "healthy": False,
                "status": "missing_api_key",
                "message": "GEMINI_API_KEY environment variable is not configured."
            }

        if not self.client:
            self._init_client()
            if not self.client:
                return {
                    "healthy": False,
                    "status": "client_init_failed",
                    "message": "Failed to initialize Gemini client with provided key."
                }

        model_to_test = Config.GEMINI_MODEL if Config.GEMINI_MODEL in self.VALID_MODELS else "gemini-3.5-flash-lite"
        try:
            res = self.client.models.generate_content(
                model=model_to_test,
                contents="Ping"
            )
            if res and res.text:
                return {
                    "healthy": True,
                    "status": "connected",
                    "model_tested": model_to_test,
                    "message": "Gemini API connection is active and responding."
                }
        except Exception as e:
            err_type = type(e).__name__
            err_str = str(e)
            status_code = "error"
            if "401" in err_str or "403" in err_str:
                status_code = "authentication_failed"
            elif "429" in err_str:
                status_code = "rate_limited"
            elif "503" in err_str:
                status_code = "service_unavailable"
            elif "timed out" in err_str.lower() or "timeout" in err_str.lower():
                status_code = "timeout"

            logger.warning(f"Gemini health-check probe failed: {err_type} - {err_str[:120]}")
            return {
                "healthy": False,
                "status": status_code,
                "model_tested": model_to_test,
                "message": f"Gemini connection probe failed: {err_type}"
            }

        return {
            "healthy": False,
            "status": "empty_response",
            "message": "Gemini returned empty response."
        }

    def _execute_with_retry(self, prompt, preferred_model=None):
        """
        Executes generation with model cascade and exponential backoff.
        """
        if not self.api_key or not self.client:
            self._init_client()
            if not self.client:
                return None, "Gemini API key is not configured. Please set GEMINI_API_KEY in .env."

        # Candidate models with user's preferred first
        models = []
        primary = preferred_model or Config.GEMINI_MODEL
        if primary and primary not in models:
            models.append(primary)
        for m in self.VALID_MODELS:
            if m not in models:
                models.append(m)

        max_retries = Config.GEMINI_MAX_RETRIES
        last_error = "Unknown error"

        for model_name in models:
            for attempt in range(max_retries + 1):
                try:
                    logger.info(f"Attempting Gemini generation using model '{model_name}' (attempt {attempt + 1})...")
                    response = self.client.models.generate_content(
                        model=model_name,
                        contents=prompt
                    )
                    if response and response.text:
                        logger.info(f"Gemini generation succeeded with model '{model_name}'.")
                        return {
                            "text": response.text.strip(),
                            "model_used": model_name
                        }, None
                except Exception as e:
                    err_str = str(e)
                    err_type = type(e).__name__
                    last_error = f"{err_type}: {err_str[:160]}"
                    logger.warning(f"Model '{model_name}' attempt {attempt + 1} failed: {last_error}")

                    # If authentication error (401/403), retrying will not help
                    if "401" in err_str or "403" in err_str or "API_KEY_INVALID" in err_str:
                        return None, "Gemini authentication failed (Invalid API Key or unauthorized access)."

                    # If model not found (404), break immediately to next model in cascade
                    if "404" in err_str or "NOT_FOUND" in err_str:
                        break

                    # If 429 or 503 or timeout, wait with exponential backoff before next attempt
                    if attempt < max_retries and ("429" in err_str or "503" in err_str or "timeout" in err_str.lower()):
                        sleep_time = (2 ** attempt) * 0.75
                        time.sleep(sleep_time)

        return None, f"All Gemini models unavailable. Last error: {last_error}"

    def generate_chat_response(self, user_message, academic_context, conversation_history=None):
        """
        Generates context-aware academic advisory response using Google Gemini.
        Grounds responses strictly in actual database records.
        """
        system_instruction = (
            "You are GradeWise AI, an expert, encouraging Academic Copilot and study strategist for an LPU engineering student.\n"
            "You have direct real-time access to the student's actual database profile, current semester coursework, historical marksheets, backlogs, selected certifications, and weekly study timetable.\n\n"
            "Capabilities & Response Rules:\n"
            "1. Ground all feedback in the provided student data. Do NOT invent fake courses or fabricated grades.\n"
            "2. Current Semester: Explain the student's active semester courses, their credit weightings, and recommended study priorities.\n"
            "3. Backlog Recovery: If the student has backlogs, provide compassionate, tactical strategies to clear them without compromising active semester courses.\n"
            "4. Career Certifications: Explain why their selected certifications matter for their target career role, and how to allocate weekend deep work hours.\n"
            "5. Study Timetable & Limits: Explain the strict study hour allocations: Weekdays max 3.0h (17:30-21:00 outside 9-5 classes), Weekends max 6.0h (deep work & labs). Explain how missed sessions can be automatically rebalanced to the weekend buffer.\n"
            "6. Technical & Programming: Directly and clearly answer general computer science, mathematics, coding, and engineering questions with concise code examples and explanations.\n"
            "7. Tone: Actionable, empathetic, structured with clean Markdown headings, bullet points, and bold key terms.\n"
        )

        context_str = f"""
=== STUDENT ACADEMIC PROFILE ===
Student Name: {academic_context.get('student_name', 'Student')}
Program: {academic_context.get('program', 'B.Tech CSE - AI and ML')}
Current Enrolled Semester: Semester {academic_context.get('current_semester', 3)}
Target Career Role: {academic_context.get('career_role', 'Full Stack Software Engineer')}
Current CGPA: {academic_context.get('current_cgpa', 'N/A')}
Target CGPA: {academic_context.get('target_cgpa', '9.00')}
Total Enrolled Credits: {academic_context.get('total_credits', 0)}

=== ACTIVE SEMESTER COURSEWORK ===
{academic_context.get('current_courses_summary', 'No active semester courses enrolled yet.')}

=== UNRESOLVED BACKLOGS & PRIORITIES ===
{academic_context.get('backlogs_summary', 'None (Clean academic record - No unresolved backlogs).')}

=== SELECTED CAREER CERTIFICATIONS ===
{academic_context.get('selected_certs_summary', 'None currently selected.')}

=== WEEKLY STUDY TIMETABLE & CONSTRAINTS ===
{academic_context.get('timetable_summary', 'Timetable not generated yet.')}

=== RECORDED HISTORICAL SEMESTERS & GRADES ===
{academic_context.get('semesters_summary', 'No historical semesters recorded yet.')}

=== MACHINE LEARNING FORECAST & ROADMAP ===
ML Predicted Next SGPA: {academic_context.get('ml_predicted_sgpa', 'Not enough data')}
Subject Clusters: {academic_context.get('subject_clusters', 'N/A')}

=== CURRENT STUDY TASKS STATUS ===
Pending Tasks: {academic_context.get('pending_tasks_count', 0)}
Completed Tasks: {academic_context.get('completed_tasks_count', 0)}
Overdue / Incomplete Tasks: {academic_context.get('overdue_tasks_summary', 'None')}
"""

        # Append recent dialogue history for conversation continuity
        history_str = ""
        if conversation_history:
            turns = []
            for item in conversation_history[-8:]:
                speaker = "Student" if item.get("role") == "user" else "Copilot AI"
                turns.append(f"{speaker}: {item.get('content', '')}")
            history_str = "\n=== RECENT CONVERSATION CONTEXT ===\n" + "\n".join(turns) + "\n"

        full_prompt = f"{system_instruction}\n\n{context_str}\n{history_str}\nStudent's New Question: {user_message}"
        result, err = self._execute_with_retry(full_prompt)

        if result:
            return {
                "success": True,
                "reply": result["text"],
                "model_used": result["model_used"]
            }
        else:
            return {
                "success": False,
                "error": err or "Gemini API service temporarily unavailable."
            }

    def get_timetable_recommendations(self, student_info, current_courses, backlogs, selected_certs):
        """
        Uses Gemini as an academic planning assistant to offer structured prioritization advice.
        The deterministic scheduler uses these weights if valid, or falls back seamlessly if Gemini fails.
        """
        courses_str = "\n".join([f"- {c['code']}: {c['name']} ({c['credits']} Credits)" for c in current_courses])
        backlogs_str = "\n".join([f"- {b['code']}: {b['name']} (Orig Sem: {b.get('original_semester')}, Grade: {b.get('grade')}, Attempts: {b.get('attempts', 1)})" for b in backlogs]) if backlogs else "None"
        certs_str = "\n".join([f"- {c['title']} ({c.get('provider', 'Industry')}) [Progress: {c.get('progress_pct', 0)}%]" for c in selected_certs]) if selected_certs else "None"

        prompt = f"""
You are an expert LPU Engineering Study Planner. Provide high-yield study prioritization advice for a student.

STUDENT PROFILE:
- Program: {student_info.get('program', 'B.Tech CSE')}
- Current Semester: Semester {student_info.get('current_semester', 3)}
- Cumulative CGPA: {student_info.get('current_cgpa', 7.0)}
- Target Role: {student_info.get('career_role', 'Software Engineer')}

CURRENT SEMESTER ACTIVE COURSES:
{courses_str}

UNRESOLVED BACKLOGS:
{backlogs_str}

SELECTED CERTIFICATIONS:
{certs_str}

CONSTRAINTS:
- Weekday evenings: Strictly max 3.0 hours/day (5:30 PM - 9:00 PM).
- Weekends: Max 6.0 hours/day.

Return a STRICT JSON response:
{{
  "high_priority_subjects": ["list", "of", "course_codes"],
  "backlog_strategy": "short tactical advice for clearing any backlogs",
  "recommended_focus": "key focus for this week",
  "subject_study_tips": {{ "COURSE_CODE": "Specific 1-sentence tip" }}
}}
Respond ONLY with valid JSON.
"""
        result, err = self._execute_with_retry(prompt)
        if not result:
            return None

        import json
        text = result["text"]
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()

        try:
            data = json.loads(text)
            return {
                "source": "gemini",
                "model_used": result["model_used"],
                "data": data
            }
        except Exception as e:
            logger.warning(f"Failed to parse Gemini timetable recommendations JSON: {e}")
            return None

gemini_service = GeminiService()
