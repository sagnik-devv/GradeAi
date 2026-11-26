import os
import time
import json
import logging
from typing import Optional, Dict, Any

from backend.config import Config

logger = logging.getLogger("GradeWise.ResumeGemini")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(asctime)s] [GradeWise.ResumeGemini] [%(levelname)s] %(message)s")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

class ResumeGeminiClient:
    """
    Dedicated, isolated Gemini AI client for the GradeWise AI Resume Builder.
    Uses official google-genai SDK, independent API key configuration, and
    automatic retry with exponential backoff for rate limits and transient 503s.
    """
    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None):
        self.api_key = api_key or Config.RESUME_GEMINI_API_KEY or Config.GEMINI_API_KEY
        self.model = model or Config.RESUME_GEMINI_MODEL
        self.fallback_models = ["gemini-3.5-flash-lite", "gemini-3.8-flash"]
        self.timeout_seconds = getattr(Config, "RESUME_GEMINI_TIMEOUT_SECONDS", 15)
        self.max_retries = getattr(Config, "RESUME_GEMINI_MAX_RETRIES", 2)
        self._client = None
        self._init_client()

    def _init_client(self):
        if not self.api_key:
            logger.warning("No RESUME_GEMINI_API_KEY or GEMINI_API_KEY found. AI features will use deterministic heuristics.")
            return

        try:
            from google import genai
            self._client = genai.Client(api_key=self.api_key)
            logger.info("Resume Gemini Client initialized successfully with model: %s", self.model)
        except Exception as e:
            logger.error("Failed to initialize Google Gen AI SDK for Resume Builder: %s", str(e))
            self._client = None

    def is_configured(self) -> bool:
        return self._client is not None and bool(self.api_key)

    def generate_content(self, prompt: str, system_instruction: Optional[str] = None, temperature: float = 0.3) -> str:
        """
        Generates text using the Resume Gemini client with fallback models and retry logic.
        """
        if not self.is_configured():
            raise RuntimeError("Resume Gemini API is not configured. Please supply a valid RESUME_GEMINI_API_KEY.")

        models_to_try = [self.model]
        for fm in self.fallback_models:
            if fm not in models_to_try:
                models_to_try.append(fm)

        last_error = None
        for model_id in models_to_try:
            for attempt in range(self.max_retries + 1):
                try:
                    logger.info("Resume AI Request: Model=%s, Attempt=%d", model_id, attempt + 1)
                    config_args = {"temperature": temperature}
                    if system_instruction:
                        config_args["system_instruction"] = system_instruction

                    response = self._client.models.generate_content(
                        model=model_id,
                        contents=prompt,
                        config=config_args
                    )

                    if response and hasattr(response, "text") and response.text:
                        return response.text.strip()
                    else:
                        raise ValueError("Received empty or malformed response from Gemini API.")

                except Exception as e:
                    err_msg = str(e)
                    last_error = e
                    logger.warning("Resume AI model %s attempt %d failed: %s", model_id, attempt + 1, err_msg)
                    # Handle rate limits or temporary high demand
                    if ("429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg or "503" in err_msg or "UNAVAILABLE" in err_msg) and attempt < self.max_retries:
                        sleep_time = (2 ** attempt) * 1.5
                        time.sleep(sleep_time)
                        continue
                    else:
                        break # Try next fallback model

        raise RuntimeError(f"Resume Gemini API generation failed after retries: {last_error}")

    def generate_structured_json(self, prompt: str, system_instruction: Optional[str] = None) -> Dict[str, Any]:
        """
        Generates structured JSON using Resume Gemini, extracting and parsing JSON safely.
        """
        json_prompt = (
            f"{prompt}\n\n"
            "CRITICAL FORMATTING REQUIREMENT:\n"
            "Return strictly valid JSON only. Do not wrap in markdown quotes if possible, "
            "or if using markdown, use ```json ... ``` blocks. Do not add conversational prelude or trailing remarks."
        )
        raw_text = self.generate_content(json_prompt, system_instruction=system_instruction, temperature=0.2)
        
        # Clean markdown codeblocks
        cleaned = raw_text.strip()
        if "```json" in cleaned:
            cleaned = cleaned.split("```json")[1].split("```")[0].strip()
        elif "```" in cleaned:
            cleaned = cleaned.split("```")[1].split("```")[0].strip()

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as jde:
            logger.error("Failed to parse JSON from Resume Gemini: %s\nRaw output was:\n%s", jde, raw_text)
            # Try to locate { ... } or [ ... ]
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end != -1 and end > start:
                try:
                    return json.loads(cleaned[start:end+1])
                except Exception:
                    pass
            raise RuntimeError(f"Malformed JSON returned by Resume Gemini: {raw_text[:200]}")

resume_gemini_client = ResumeGeminiClient()
