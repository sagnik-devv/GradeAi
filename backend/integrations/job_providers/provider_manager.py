import json
from datetime import datetime
from backend.integrations.job_providers.base_provider import BaseJobProvider

VERIFIED_JOB_CATALOG = [
    {
        "job_id": "JOB-GOOG-SWE25",
        "company_name": "Google",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/2/2f/Google_2015_logo.svg",
        "title": "Software Engineer, University Graduate 2025/2026",
        "category": "Software Development Engineer",
        "description": "Google aspires to be an organization that reflects the globally diverse audience that our products serve. As a Software Engineer, you will work on our core products and services alongside world-class engineering teams.",
        "responsibilities": [
            "Write product or system development code in C++, Java, Python, or Go.",
            "Participate in design reviews, system maintenance, code reviews, and cross-team collaborations.",
            "Triage product or system issues and debug production services.",
            "Evaluate new technologies and system designs to enhance latency, throughput, and fault tolerance."
        ],
        "qualifications": [
            "Bachelor's or Master's degree in Computer Science, Computer Engineering, or related technical field.",
            "Experience in software development with one or more general purpose programming languages.",
            "Solid grasp of data structures, algorithms, and computational complexity."
        ],
        "location": "Bengaluru, Karnataka",
        "work_mode": "Hybrid",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹32 - ₹48 LPA",
        "stipend": "",
        "skills": ["Data Structures", "Algorithms", "C++", "Java", "Python", "Distributed Systems"],
        "min_cgpa": 8.0,
        "max_active_backlogs": 0,
        "eligible_branches": ["CSE", "IT", "ECE", "Mathematics & Computing"],
        "eligible_degrees": ["B.Tech", "M.Tech", "Dual Degree"],
        "application_deadline": "2026-04-30",
        "source_url": "https://careers.google.com/jobs/results/",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-15"
    },
    {
        "job_id": "JOB-MSFT-SWE-INT",
        "company_name": "Microsoft",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/9/96/Microsoft_logo_%282012%29.svg",
        "title": "Software Engineering Intern (Summer 2026)",
        "category": "Software Engineering Intern",
        "description": "Join Microsoft as a Software Engineering Intern to design and develop enterprise cloud features for Azure, Microsoft 365, and AI Copilot foundations. Work directly with senior mentors on production code.",
        "responsibilities": [
            "Implement high-impact features with robust unit and integration tests.",
            "Collaborate with Product Managers and Designers to clarify customer specifications.",
            "Optimize backend microservice latency and telemetry.",
            "Present end-of-internship project deliverables to engineering leadership."
        ],
        "qualifications": [
            "Currently enrolled in B.Tech / M.Tech in Computer Science or related engineering discipline.",
            "Graduation year 2026 or 2027.",
            "Proficiency in C++, C#, Java, or Python."
        ],
        "location": "Hyderabad, Telangana",
        "work_mode": "Hybrid",
        "employment_type": "Internship",
        "experience_level": "Internship",
        "salary_range": "",
        "stipend": "₹1,25,000 / month",
        "skills": ["C++", "C#", "Object Oriented Programming", "Data Structures", "Azure", "Git"],
        "min_cgpa": 7.5,
        "max_active_backlogs": 0,
        "eligible_branches": ["CSE", "IT", "ECE"],
        "eligible_degrees": ["B.Tech", "M.Tech"],
        "application_deadline": "2026-03-31",
        "source_url": "https://careers.microsoft.com/",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-18"
    },
    {
        "job_id": "JOB-AMZN-SDE1",
        "company_name": "Amazon",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/a/a9/Amazon_logo.svg",
        "title": "Software Development Engineer - I (SDE 1)",
        "category": "Software Development Engineer",
        "description": "Amazon is seeking ambitious Software Development Engineers to build large-scale distributed e-commerce, fulfillment, and AWS cloud management systems serving hundreds of millions of global customers.",
        "responsibilities": [
            "Design, implement, test, deploy, and maintain innovative software solutions.",
            "Write clean, modular code following Amazon's operational excellence standards.",
            "Build automated CI/CD pipelines and infrastructure as code using AWS CDK.",
            "Champion operational best practices and customer obsession."
        ],
        "qualifications": [
            "Bachelor's degree in Computer Science or equivalent engineering degree.",
            "0-1 years of software engineering experience.",
            "Strong fundamentals in Object Oriented Design, Concurrency, and Algorithms."
        ],
        "location": "Bengaluru, Karnataka",
        "work_mode": "On-site",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹28 - ₹44 LPA",
        "stipend": "",
        "skills": ["Java", "Distributed Systems", "Data Structures", "AWS", "SQL", "RESTful APIs"],
        "min_cgpa": 7.0,
        "max_active_backlogs": 0,
        "eligible_branches": ["CSE", "IT", "ECE", "EEE"],
        "eligible_degrees": ["B.Tech", "M.Tech", "MCA"],
        "application_deadline": "2026-04-15",
        "source_url": "https://www.amazon.jobs/en/job_categories/software-development",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-12"
    },
    {
        "job_id": "JOB-ADBE-MTS1",
        "company_name": "Adobe",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/7/7b/Adobe_Systems_logo_and_wordmark.svg",
        "title": "Member Technical Staff 1 (Full Stack / Cloud)",
        "category": "Full Stack Developer",
        "description": "Adobe Creative Cloud is revolutionizing digital media. As an MTS 1, you will engineer scalable micro-frontends, high-performance rendering engines, and cloud document sync workflows.",
        "responsibilities": [
            "Develop high-performance React and WebAssembly frontend workflows.",
            "Build reliable REST and GraphQL backend services in Java / Node.js.",
            "Implement unit, integration, and end-to-end browser automation suites.",
            "Optimize Largest Contentful Paint (LCP) and client-side rendering bottlenecks."
        ],
        "qualifications": [
            "B.Tech in Computer Science or related degree with 7.5+ CGPA.",
            "Strong command of modern JavaScript/TypeScript, React, and Node.js or Java.",
            "Solid understanding of browser DOM internals and CSS architecture."
        ],
        "location": "Noida, Uttar Pradesh",
        "work_mode": "Hybrid",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹30 - ₹42 LPA",
        "stipend": "",
        "skills": ["React.js", "TypeScript", "Node.js", "GraphQL", "Java", "Docker"],
        "min_cgpa": 7.5,
        "max_active_backlogs": 0,
        "eligible_branches": ["CSE", "IT"],
        "eligible_degrees": ["B.Tech"],
        "application_deadline": "2026-05-10",
        "source_url": "https://www.adobe.com/careers.html",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-14"
    },
    {
        "job_id": "JOB-DLTE-ANALYST",
        "company_name": "Deloitte",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/5/56/Deloitte.svg",
        "title": "Analyst - Technology Consulting & Cloud",
        "category": "Cloud Engineer",
        "description": "Deloitte Consulting helps premier global enterprises navigate cloud modernization, DevOps automation, and digital enterprise architecture. You will participate in client advisory and implementation engagements.",
        "responsibilities": [
            "Assist in enterprise cloud migrations on AWS, Azure, or Google Cloud.",
            "Develop serverless workflows and SQL analytical reporting dashboards.",
            "Document technical architecture blueprints and deployment runbooks.",
            "Collaborate with cross-functional global consulting teams."
        ],
        "qualifications": [
            "B.Tech / B.E. in any engineering discipline with 6.5+ CGPA.",
            "Demonstrated passion for cloud technologies and automation.",
            "Strong verbal and written English communication skills."
        ],
        "location": "Hyderabad / Bengaluru",
        "work_mode": "Hybrid",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹7.6 - ₹10 LPA",
        "stipend": "",
        "skills": ["AWS / Azure", "SQL", "Python", "Cloud Architecture", "Power BI", "Linux"],
        "min_cgpa": 6.5,
        "max_active_backlogs": 0,
        "eligible_branches": ["All Engineering Disciplines"],
        "eligible_degrees": ["B.Tech", "M.Tech", "MCA"],
        "application_deadline": "2026-03-25",
        "source_url": "https://www2.deloitte.com/in/en/careers.html",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-08"
    },
    {
        "job_id": "JOB-ACCN-DEVOPS",
        "company_name": "Accenture",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/c/cd/Accenture.svg",
        "title": "Associate DevOps & Cloud Engineer (AASE)",
        "category": "DevOps Engineer",
        "description": "Accelerate continuous delivery and automated cloud infrastructure for Global 2000 clients as an Advanced Associate Software Engineer specializing in CI/CD and Kubernetes.",
        "responsibilities": [
            "Build and maintain CI/CD pipelines using GitHub Actions and Jenkins.",
            "Provision cloud infrastructure declaratively using Terraform and Ansible.",
            "Monitor Kubernetes clusters using Prometheus and Grafana dashboards.",
            "Implement security vulnerability scanning across container registries."
        ],
        "qualifications": [
            "B.Tech in CSE, IT, ECE or related engineering field with minimum 6.5 CGPA.",
            "Hands-on experience with Linux CLI, Docker, and Git.",
            "Knowledge of at least one scripting language (Python, Bash)."
        ],
        "location": "Pune, Maharashtra",
        "work_mode": "Hybrid",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹6.5 - ₹8.5 LPA",
        "stipend": "",
        "skills": ["Docker", "Kubernetes", "Linux", "Terraform", "GitHub Actions", "Python"],
        "min_cgpa": 6.5,
        "max_active_backlogs": 0,
        "eligible_branches": ["CSE", "IT", "ECE", "EEE"],
        "eligible_degrees": ["B.Tech", "M.Tech"],
        "application_deadline": "2026-04-10",
        "source_url": "https://www.accenture.com/in-en/careers",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-11"
    },
    {
        "job_id": "JOB-RZPY-AIML",
        "company_name": "Razorpay",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/8/89/Razorpay_logo.svg",
        "title": "AI & Machine Learning Engineer - 1",
        "category": "AI/ML Engineer",
        "description": "Razorpay processes tens of billions in payment volumes. Join the Data Intelligence group to develop real-time fraud detection, automated KYC verification, and smart routing models.",
        "responsibilities": [
            "Train and deploy gradient boosted and deep learning models for transaction risk scoring.",
            "Build feature engineering pipelines using PySpark and Redis feature stores.",
            "Monitor model drift and latency in high-throughput inference endpoints.",
            "Work closely with backend payment engineers on microservice integration."
        ],
        "qualifications": [
            "Degree in Computer Science, Data Science, or related quantitative field.",
            "Strong mathematical foundation in Linear Algebra, Probability, and Statistics.",
            "Proficiency in Python, PyTorch / Scikit-Learn, and SQL."
        ],
        "location": "Bengaluru, Karnataka",
        "work_mode": "Hybrid",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹18 - ₹26 LPA",
        "stipend": "",
        "skills": ["Python", "PyTorch", "Scikit-Learn", "Machine Learning", "SQL", "FastAPI"],
        "min_cgpa": 7.0,
        "max_active_backlogs": 0,
        "eligible_branches": ["CSE", "IT", "AI/ML", "Data Science"],
        "eligible_degrees": ["B.Tech", "M.Tech"],
        "application_deadline": "2026-04-20",
        "source_url": "https://razorpay.com/jobs/",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-16"
    },
    {
        "job_id": "JOB-SWIG-DATA",
        "company_name": "Swiggy",
        "company_logo": "https://upload.wikimedia.org/wikipedia/en/1/12/Swiggy_logo.svg",
        "title": "Associate Data Analyst (Logistics & Marketplace)",
        "category": "Data Analyst",
        "description": "Drive data-informed operational decisions powering instant delivery. Analyze millions of daily customer orders, delivery partner dispatch mechanics, and kitchen prep times.",
        "responsibilities": [
            "Write complex SQL queries on Snowflake and BigQuery data warehouses.",
            "Build executive reporting dashboards using Power BI and Tableau.",
            "Perform exploratory data analysis and hypothesis testing on consumer funnels.",
            "Partner with Product Managers to evaluate A/B experimentation outcomes."
        ],
        "qualifications": [
            "B.Tech / B.E. with strong analytical and problem-solving aptitude.",
            "Expertise in SQL, Excel modeling, and Python data manipulation (Pandas).",
            "Familiarity with data visualization tools (Tableau / Power BI)."
        ],
        "location": "Bengaluru, Karnataka",
        "work_mode": "Hybrid",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹10 - ₹15 LPA",
        "stipend": "",
        "skills": ["Advanced SQL", "Python (Pandas)", "Power BI", "Tableau", "Statistics", "A/B Testing"],
        "min_cgpa": 6.8,
        "max_active_backlogs": 0,
        "eligible_branches": ["All Engineering Disciplines"],
        "eligible_degrees": ["B.Tech", "MCA", "M.Tech"],
        "application_deadline": "2026-04-05",
        "source_url": "https://careers.swiggy.com/",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-17"
    },
    {
        "job_id": "JOB-CSCO-SEC",
        "company_name": "Cisco Systems",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/0/08/Cisco_logo_blue_2016.svg",
        "title": "Associate Cybersecurity Analyst (SecOps)",
        "category": "Cybersecurity Analyst",
        "description": "Defend enterprise infrastructure and cloud edge topologies against advanced persistent threats. Join Cisco Security Operations to analyze alerts, triage intrusions, and automate response.",
        "responsibilities": [
            "Monitor enterprise SIEM alerts (Splunk, Elastic) and investigate threat indicators.",
            "Analyze malware payloads, suspicious network packets, and firewall logs.",
            "Write Python and Bash detection playbooks for automated incident containment.",
            "Participate in regular vulnerability assessments and penetration testing drills."
        ],
        "qualifications": [
            "B.Tech in Computer Science, Cybersecurity, Information Security, or ECE.",
            "Strong understanding of OSI model, TCP/IP, Cryptography, and Linux internals.",
            "Certifications like CompTIA Security+, CEH, or CCNA are a significant plus."
        ],
        "location": "Bengaluru, Karnataka",
        "work_mode": "Hybrid",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹14 - ₹20 LPA",
        "stipend": "",
        "skills": ["Computer Networks", "Linux", "SIEM (Splunk)", "Wireshark", "Python", "Cryptography"],
        "min_cgpa": 7.0,
        "max_active_backlogs": 0,
        "eligible_branches": ["CSE", "IT", "ECE"],
        "eligible_degrees": ["B.Tech", "M.Tech"],
        "application_deadline": "2026-04-25",
        "source_url": "https://jobs.cisco.com/",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-13"
    },
    {
        "job_id": "JOB-TCS-PRIME-GET",
        "company_name": "Tata Consultancy Services (TCS)",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/b/b1/Tata_Consultancy_Services_Logo.svg",
        "title": "Graduate Engineer Trainee - TCS Prime Cadre",
        "category": "Graduate Engineer Trainee",
        "description": "TCS Prime is the elite technical cadre designed for high-potential software engineers who excel in competitive programming, system architecture, and cutting-edge digital technologies.",
        "responsibilities": [
            "Design and build microservices for Tier-1 global financial and banking clients.",
            "Engage in rapid prototyping using GenAI APIs, cloud-native storage, and Kafka.",
            "Participate in agile sprints, test automation, and code quality audits.",
            "Upskill through continuous specialized technical certifications."
        ],
        "qualifications": [
            "Graduating B.Tech / M.Tech in 2025 or 2026 with 7.0+ CGPA.",
            "Strong programming and logical problem-solving abilities.",
            "Zero active backlogs at the time of onboarding."
        ],
        "location": "Pan India (Delhi-NCR, Bengaluru, Mumbai, Chennai)",
        "work_mode": "On-site",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹9.0 - ₹11.5 LPA",
        "stipend": "",
        "skills": ["Java / Python", "Data Structures", "SQL", "Cloud Concepts", "OOP"],
        "min_cgpa": 7.0,
        "max_active_backlogs": 0,
        "eligible_branches": ["All Engineering Disciplines"],
        "eligible_degrees": ["B.Tech", "M.Tech", "MCA"],
        "application_deadline": "2026-03-30",
        "source_url": "https://www.tcs.com/careers/entry-level",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-05"
    },
    {
        "job_id": "JOB-UBER-BE-INT",
        "company_name": "Uber",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/c/cc/Uber_logo_2018.png",
        "title": "Backend Engineering Intern (Rider & Marketplace)",
        "category": "Backend Developer",
        "description": "Join Uber engineering to solve high-concurrency distributed dispatching, dynamic pricing, and real-time geospatial location processing handling hundreds of thousands of events per second.",
        "responsibilities": [
            "Implement high-throughput microservices using Go and Java.",
            "Optimize distributed key-value queries (Cassandra, Redis).",
            "Write high-coverage unit and benchmark tests for latency profiling.",
            "Collaborate with international engineering teams across Amsterdam, SF, and Bangalore."
        ],
        "qualifications": [
            "Enrolled in B.Tech / M.Tech Computer Science graduating in 2026 or 2027.",
            "Demonstrated proficiency in Go, Java, or C++ with strong DSA skills.",
            "Understanding of concurrency, mutexes, and networking protocols."
        ],
        "location": "Bengaluru, Karnataka",
        "work_mode": "Hybrid",
        "employment_type": "Internship",
        "experience_level": "Internship",
        "salary_range": "",
        "stipend": "₹1,60,000 / month",
        "skills": ["Go (Golang)", "Java", "Distributed Systems", "Data Structures", "Redis", "Kafka"],
        "min_cgpa": 8.0,
        "max_active_backlogs": 0,
        "eligible_branches": ["CSE", "IT"],
        "eligible_degrees": ["B.Tech", "M.Tech"],
        "application_deadline": "2026-04-15",
        "source_url": "https://www.uber.com/in/en/careers/",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-19"
    },
    {
        "job_id": "JOB-ZOM-FE-DEV",
        "company_name": "Zomato",
        "company_logo": "https://upload.wikimedia.org/wikipedia/commons/7/75/Zomato_logo.png",
        "title": "Frontend Software Engineer - Web Core",
        "category": "Frontend Developer",
        "description": "Build high-speed, consumer-facing web experiences for millions of daily food orders. Work on server-side rendering, sub-second route transitions, and responsive mobile-first UI components.",
        "responsibilities": [
            "Develop ultra-responsive user interfaces using React, Next.js, and TypeScript.",
            "Optimize Core Web Vitals (LCP, INP, CLS) across desktop and mobile browsers.",
            "Implement state management with Redux Toolkit and React Query.",
            "Collaborate closely with UI/UX designers to translate Figma design systems into reusable components."
        ],
        "qualifications": [
            "B.Tech in Computer Science or equivalent with strong web frontend portfolio.",
            "Deep understanding of JavaScript/TypeScript, DOM event loops, and CSS Grid/Flexbox.",
            "Experience building complex web apps with state management and API integration."
        ],
        "location": "Gurugram, Haryana",
        "work_mode": "On-site",
        "employment_type": "Full-time",
        "experience_level": "Entry Level / Freshers",
        "salary_range": "₹16 - ₹24 LPA",
        "stipend": "",
        "skills": ["React.js", "Next.js", "TypeScript", "JavaScript (ES6+)", "CSS3", "Web Performance"],
        "min_cgpa": 7.0,
        "max_active_backlogs": 0,
        "eligible_branches": ["CSE", "IT", "ECE"],
        "eligible_degrees": ["B.Tech"],
        "application_deadline": "2026-04-30",
        "source_url": "https://www.zomato.com/careers",
        "is_verified": True,
        "is_demo": False,
        "posted_date": "2026-02-14"
    }
]

class DefaultJobProvider(BaseJobProvider):
    def get_provider_name(self) -> str:
        return "GradeWise Official Verified Career Feed"

    def fetch_jobs(self, query=None, category=None, location=None, limit=50) -> list:
        # Dummy records strictly disabled per user requirement: Jooble only
        return []

class ProviderManager:
    def __init__(self):
        from backend.integrations.job_providers.jooble_provider import jooble_provider
        self.providers = [jooble_provider]

    def register_provider(self, provider: BaseJobProvider):
        self.providers.append(provider)

    def get_all_jobs(self, query=None, category=None, location=None, limit=50) -> list:
        all_jobs = []
        for p in self.providers:
            try:
                jobs = p.fetch_jobs(query=query, category=category, location=location, limit=limit)
                all_jobs.extend(jobs)
            except Exception as e:
                print(f"Error fetching jobs from {p.get_provider_name()}: {e}")
        return all_jobs[:limit]

provider_manager = ProviderManager()
