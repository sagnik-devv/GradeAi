import re
import html
import json
import hashlib
import urllib.request
import urllib.parse
import urllib.error
from datetime import datetime
from backend.config import Config
from backend.integrations.job_providers.base_provider import BaseJobProvider

COMMON_TECH_SKILLS = [
    "Python", "Java", "C++", "C#", "Go", "JavaScript", "TypeScript",
    "React", "Angular", "Vue", "Node.js", "Express", "Flask", "Django", "FastAPI", "Spring Boot",
    "SQL", "PostgreSQL", "MySQL", "MongoDB", "Redis",
    "Docker", "Kubernetes", "AWS", "Azure", "GCP", "Linux", "Git", "GitHub Actions",
    "CI/CD", "REST APIs", "GraphQL", "Microservices", "Data Structures", "Algorithms",
    "Machine Learning", "Deep Learning", "TensorFlow", "PyTorch", "Pandas", "NumPy",
    "DevOps", "Terraform", "Cybersecurity", "Network Security"
]

class JoobleJobProvider(BaseJobProvider):
    def __init__(self, api_key=None, base_url=None):
        self.api_key = api_key or Config.JOOBLE_API_KEY
        self.base_url = base_url or getattr(Config, "JOOBLE_API_URL", f"https://jooble.org/api/{self.api_key}")
        self.last_error = None

    def get_provider_name(self) -> str:
        return "Jooble Real-Time Job Feed"

    def clean_text(self, text: str) -> str:
        if not text:
            return ""
        # Unescape HTML entities (&nbsp;, &amp;, etc.)
        cleaned = html.unescape(text)
        # Strip HTML tags
        cleaned = re.sub(r"<[^>]+>", " ", cleaned)
        # Normalize whitespace and newlines
        cleaned = re.sub(r"[\r\n\t]+", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned.strip()

    def extract_skills(self, text: str, title: str) -> list:
        combined = f"{title} {text}".lower()
        extracted = []
        for skill in COMMON_TECH_SKILLS:
            # Word boundary matching
            pattern = r"\b" + re.escape(skill.lower()) + r"\b"
            if re.search(pattern, combined):
                extracted.append(skill)
        
        # If no skills detected, provide intelligent defaults based on title
        if not extracted:
            if "python" in combined:
                extracted = ["Python", "SQL", "Git"]
            elif "frontend" in combined or "react" in combined:
                extracted = ["JavaScript", "React", "HTML/CSS", "Git"]
            elif "backend" in combined or "java" in combined:
                extracted = ["Java", "Spring Boot", "SQL", "REST APIs"]
            elif "devops" in combined or "cloud" in combined:
                extracted = ["Docker", "Linux", "AWS", "CI/CD"]
            else:
                extracted = ["Data Structures", "Algorithms", "Python", "SQL", "Git"]

        return extracted[:6]

    def categorize_job(self, title: str) -> str:
        t = title.lower()
        if "intern" in t or "trainee" in t:
            if "graduate" in t or "get" in t:
                return "Graduate Engineer Trainee"
            return "Software Engineering Intern"
        if "frontend" in t or "front-end" in t or "ui" in t:
            return "Frontend Developer"
        if "backend" in t or "back-end" in t:
            return "Backend Developer"
        if "full stack" in t or "fullstack" in t:
            return "Full Stack Developer"
        if "machine learning" in t or "ai" in t or "deep learning" in t:
            return "AI/ML Engineer"
        if "data analyst" in t or "business analyst" in t:
            return "Data Analyst"
        if "data scientist" in t:
            return "Data Scientist"
        if "devops" in t or "cloud" in t or "site reliability" in t or "sre" in t:
            return "Cloud & DevOps Engineer"
        if "security" in t or "cyber" in t:
            return "Cybersecurity Analyst"
        return "Software Development Engineer"

    def determine_work_mode(self, location: str, snippet: str, title: str) -> str:
        combined = f"{location} {snippet} {title}".lower()
        if "remote" in combined or "work from home" in combined or "wfh" in combined:
            return "Remote"
        if "hybrid" in combined:
            return "Hybrid"
        return "On-site"

    CATEGORY_KEYWORD_MAP = {
        "Software Development Engineer": "Software Engineer",
        "Frontend Developer": "Frontend Developer",
        "Backend Developer": "Backend Developer",
        "Full Stack Developer": "Full Stack Developer",
        "AI/ML Engineer": "Machine Learning Engineer",
        "Data Analyst": "Data Analyst",
        "Data Scientist": "Data Scientist",
        "Cloud Engineer": "Cloud Engineer",
        "Cybersecurity Analyst": "Cybersecurity",
        "Graduate Engineer Trainee": "Graduate Engineer Trainee",
        "Software Engineering Intern": "Software Intern",
        "Internship": "Software Intern",
    }

    def fetch_jobs(self, query=None, category=None, location=None, page=1, limit=20) -> list:
        if not self.api_key:
            return []

        if query:
            search_keywords = query
        elif category and category.lower() != "all":
            search_keywords = self.CATEGORY_KEYWORD_MAP.get(category, category)
        else:
            search_keywords = "Software Engineer"

        target_location = location if (location and location.lower() != "all") else "India"

        payload = {
            "keywords": search_keywords,
            "location": target_location,
            "page": int(page)
        }

        self.last_error = None
        candidate_urls = [self.base_url]
        if "://jooble.org/api/" in self.base_url:
            candidate_urls.append(self.base_url.replace("://jooble.org/api/", "://in.jooble.org/api/"))
        elif "://in.jooble.org/api/" in self.base_url:
            candidate_urls.append(self.base_url.replace("://in.jooble.org/api/", "://jooble.org/api/"))

        raw_jobs = None
        last_exc = None
        for endpoint in candidate_urls:
            try:
                req = urllib.request.Request(
                    endpoint,
                    data=json.dumps(payload).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Accept": "application/json",
                        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
                    }
                )
                with urllib.request.urlopen(req, timeout=12) as resp:
                    if resp.status == 200:
                        data = json.loads(resp.read().decode("utf-8"))
                        raw_jobs = data.get("jobs", [])
                        self.base_url = endpoint
                        break
            except urllib.error.HTTPError as e:
                last_exc = e
                if e.code == 403:
                    continue
                break
            except Exception as e:
                last_exc = e
                break

        if raw_jobs is None:
            self.last_error = str(last_exc) if last_exc else "Jooble API request failed"
            print(f"[JoobleJobProvider] Notice: Failed to fetch live jobs ({self.last_error}). Falling back gracefully.")
            return []

        formatted_jobs = []
        try:
            for item in raw_jobs[:limit]:
                raw_title = item.get("title", "Software Engineer")
                clean_title = self.clean_text(raw_title)
                company = self.clean_text(item.get("company", "Tech Employer"))
                snippet = self.clean_text(item.get("snippet", ""))
                loc = self.clean_text(item.get("location", "India"))
                job_type = item.get("type", "Full-time")
                salary = self.clean_text(item.get("salary", ""))
                if not salary:
                    salary = "Competitive / Industry Standard"

                skills = self.extract_skills(snippet, clean_title)
                job_category = self.categorize_job(clean_title)
                work_mode = self.determine_work_mode(loc, snippet, clean_title)
                raw_id = str(item.get("id", "") or "").strip()
                if not raw_id:
                    raw_id = hashlib.md5(f"{clean_title}_{company}_{loc}".encode("utf-8")).hexdigest()[:12]
                unique_id = f"JOOBLE-{raw_id}"

                # Clean updated date
                updated_str = item.get("updated", "")
                posted_date = updated_str[:10] if updated_str else datetime.utcnow().strftime("%Y-%m-%d")

                formatted_jobs.append({
                    "job_id": unique_id,
                    "company_name": company,
                    "company_logo": f"https://ui-avatars.com/api/?name={urllib.parse.quote(company)}&background=0284c7&color=fff&bold=true",
                    "title": clean_title,
                    "category": job_category,
                    "description": snippet or f"Exciting tech career opportunity at {company}.",
                    "responsibilities": [
                        f"Contribute to engineering development for {clean_title} workstreams.",
                        "Collaborate with multi-disciplinary technology squads on architecture and code reviews.",
                        "Implement scalable, maintainable solutions utilizing modern software engineering practices."
                    ],
                    "qualifications": [
                        "Bachelor's degree in Computer Science, IT, or related technical disciplines.",
                        "Strong problem-solving foundation in data structures and modern programming.",
                        "Self-driven mindset with effective technical communication skills."
                    ],
                    "location": loc,
                    "work_mode": work_mode,
                    "employment_type": job_type or "Full-time",
                    "experience_level": "Entry Level / Campus Eligible",
                    "salary_range": salary,
                    "stipend": "",
                    "skills": skills,
                    "min_cgpa": 6.5,
                    "max_active_backlogs": 0,
                    "eligible_branches": ["CSE", "IT", "ECE"],
                    "eligible_degrees": ["B.Tech", "MCA", "M.Tech"],
                    "application_deadline": "Open until filled",
                    "source_url": item.get("link", "https://jooble.org"),
                    "is_verified": True,
                    "is_demo": False,
                    "posted_date": posted_date,
                    "provider_source": "Jooble Live Feed"
                })

            return formatted_jobs

        except Exception as e:
            self.last_error = str(e)
            print(f"[JoobleJobProvider] Notice: Failed to parse live jobs ({e}). Falling back gracefully.")
            return []

jooble_provider = JoobleJobProvider()
