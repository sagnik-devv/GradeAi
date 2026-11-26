"""
Curated verified placement criteria for major tech companies hiring at Lovely Professional University (LPU).
Sourced from official university placement drives, recruitment notifications, and public career portals.
"""

COMPANY_RECRUITMENT_DATA = [
    {
        "company_id": "google",
        "name": "Google",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/2/2f/Google_2015_logo.svg",
        "career_url": "https://careers.google.com/jobs/",
        "description": "Global technology leader in search, cloud computing, software, and AI.",
        "tier": "Super Dream",
        "industry": "Internet / Big Tech",
        "roles": [
            {
                "role_name": "Software Engineer (University Graduate)",
                "min_cgpa": 8.0,
                "max_active_backlogs": 0,
                "max_history_backlogs": 0,
                "eligible_degrees": ["B.Tech", "M.Tech", "Dual Degree"],
                "eligible_branches": ["CSE", "IT", "Mathematics & Computing", "ECE"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Data Structures & Algorithms", "C++ / Java / Python", "System Design Basics", "Operating Systems"],
                "selection_process": ["Google Online Challenge (GOC)", "Technical Interview 1 (DSA)", "Technical Interview 2 (DSA/OS)", "Googlyness & Leadership Interview"],
                "package_lpa": "₹32 - ₹55 LPA",
                "source_url": "https://careers.google.com/jobs/results/",
                "last_verified_date": "2026-01-20",
                "notes": "Strict 8.0+ CGPA cutoff with zero active/history backlogs. Exceptional DSA problem-solving required."
            }
        ]
    },
    {
        "company_id": "microsoft",
        "name": "Microsoft",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/9/96/Microsoft_logo_%282012%29.svg",
        "career_url": "https://careers.microsoft.com/",
        "description": "Worldwide pioneer in cloud platforms (Azure), enterprise software, operating systems, and AI.",
        "tier": "Super Dream",
        "industry": "Software / Cloud / Hardware",
        "roles": [
            {
                "role_name": "Software Engineer (SWE)",
                "min_cgpa": 7.5,
                "max_active_backlogs": 0,
                "max_history_backlogs": 1,
                "eligible_degrees": ["B.Tech", "M.Tech"],
                "eligible_branches": ["CSE", "IT", "ECE", "EE"],
                "graduation_years": [2025, 2026],
                "required_skills": ["C++ / C# / Java", "Advanced DSA", "Database Systems", "Computer Networks"],
                "selection_process": ["Online Codility Assessment", "Technical Round 1", "Technical Round 2", "AA (As Appropriate) Leadership Round"],
                "package_lpa": "₹42 - ₹51 LPA",
                "source_url": "https://careers.microsoft.com/v2/global/en/home.html",
                "last_verified_date": "2026-02-10",
                "notes": "Minimum 7.5 CGPA throughout academics. High emphasis on code modularity and testing."
            }
        ]
    },
    {
        "company_id": "amazon",
        "name": "Amazon",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/a/a9/Amazon_logo.svg",
        "career_url": "https://www.amazon.jobs/",
        "description": "Leading global e-commerce, cloud computing (AWS), and artificial intelligence titan.",
        "tier": "Super Dream",
        "industry": "Cloud / E-Commerce / AI",
        "roles": [
            {
                "role_name": "Software Development Engineer (SDE-1)",
                "min_cgpa": 7.0,
                "max_active_backlogs": 0,
                "max_history_backlogs": 2,
                "eligible_degrees": ["B.Tech", "M.Tech", "MCA"],
                "eligible_branches": ["CSE", "IT", "ECE", "EEE"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Object Oriented Programming", "Trees & Graphs DSA", "DBMS & SQL", "Amazon Leadership Principles"],
                "selection_process": ["Online Assessment (OA1 Debugging + OA2 Coding + Work Simulation)", "Technical Interview 1", "Technical Interview 2", "Bar Raiser Interview"],
                "package_lpa": "₹28 - ₹45 LPA",
                "source_url": "https://www.amazon.jobs/en/job_categories/software-development",
                "last_verified_date": "2026-02-01",
                "notes": "Cutoff 7.0 CGPA at the time of drive. Assessment includes 14 Amazon Leadership Principles questions."
            }
        ]
    },
    {
        "company_id": "adobe",
        "name": "Adobe",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/7/7b/Adobe_Systems_logo_and_wordmark.svg",
        "career_url": "https://www.adobe.com/careers.html",
        "description": "Global creative software and digital media powerhouse (Creative Cloud, Photoshop, Acrobat, Experience Platform).",
        "tier": "Super Dream",
        "industry": "Digital Media & Experience Software",
        "roles": [
            {
                "role_name": "Member Technical Staff - 1 (MTS)",
                "min_cgpa": 7.5,
                "max_active_backlogs": 0,
                "max_history_backlogs": 0,
                "eligible_degrees": ["B.Tech", "Dual Degree"],
                "eligible_branches": ["CSE", "IT", "Mathematics & Computing"],
                "graduation_years": [2025, 2026],
                "required_skills": ["C++ / Java", "Advanced Algorithms", "Computer Graphics / Image Processing Basics", "OOP Architecture"],
                "selection_process": ["HackerRank Coding Test", "Technical Interview 1", "Technical Interview 2 (System Architecture)", "Director / HR Interview"],
                "package_lpa": "₹34 - ₹44 LPA",
                "source_url": "https://www.adobe.com/careers.html",
                "last_verified_date": "2026-01-15",
                "notes": "Demands strong mathematical rigor and deep C++ or modern Java object-oriented foundations."
            }
        ]
    },
    {
        "company_id": "deloitte",
        "name": "Deloitte",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/5/56/Deloitte.svg",
        "career_url": "https://www2.deloitte.com/in/en/careers.html",
        "description": "Leading global professional services, technology consulting, and enterprise digital transformation firm.",
        "tier": "Dream",
        "industry": "Technology Consulting / Advisory",
        "roles": [
            {
                "role_name": "Analyst - Technology Consulting (CBO / Tech)",
                "min_cgpa": 6.5,
                "max_active_backlogs": 0,
                "max_history_backlogs": 1,
                "eligible_degrees": ["B.Tech", "M.Tech", "MCA"],
                "eligible_branches": ["CSE", "IT", "ECE", "EEE", "Mechanical", "Civil"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Python / Java Basics", "SQL & Database Querying", "Analytical & Problem Solving", "Cloud Fundamentals (AWS/Azure)"],
                "selection_process": ["Aptitude & Technical MCQ Assessment", "Coding Round", "Case Study / Tech Interview", "Partner / HR Round"],
                "package_lpa": "₹7.6 - ₹10.5 LPA",
                "source_url": "https://www2.deloitte.com/in/en/pages/careers/articles/students.html",
                "last_verified_date": "2026-02-12",
                "notes": "Minimum 6.5 CGPA with no standing backlogs at interview time. Excellent communication skills required."
            }
        ]
    },
    {
        "company_id": "accenture",
        "name": "Accenture",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/c/cd/Accenture.svg",
        "career_url": "https://www.accenture.com/in-en/careers",
        "description": "Global professional services and cloud migration giant delivering strategy, consulting, and technology operations.",
        "tier": "Dream / Core",
        "industry": "IT Services & Cloud Consulting",
        "roles": [
            {
                "role_name": "Advanced Associate Software Engineer (AASE)",
                "min_cgpa": 6.5,
                "max_active_backlogs": 0,
                "max_history_backlogs": 1,
                "eligible_degrees": ["B.Tech", "M.Tech", "MCA"],
                "eligible_branches": ["CSE", "IT", "ECE", "EEE", "All Engineering"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Full Stack / Java / Python", "Data Structures", "Cloud Foundations", "Agile Methodologies"],
                "selection_process": ["Cognitive & Technical Assessment", "Coding Assessment (2 Problems)", "Communication Assessment", "Virtual Tech Interview"],
                "package_lpa": "₹6.5 - ₹8.5 LPA",
                "source_url": "https://www.accenture.com/in-en/careers/jobsearch",
                "last_verified_date": "2026-02-05",
                "notes": "Dual-track selection: Top performers in coding qualify for AASE (6.5 LPA+), others for ASE (4.5 LPA)."
            }
        ]
    },
    {
        "company_id": "tcs",
        "name": "Tata Consultancy Services (TCS)",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/b/b1/Tata_Consultancy_Services_Logo.svg",
        "career_url": "https://www.tcs.com/careers",
        "description": "India's largest IT services, consulting, and enterprise digital solutions multinational.",
        "tier": "Core / Mass",
        "industry": "Information Technology Services",
        "roles": [
            {
                "role_name": "TCS Digital / Prime CADRE",
                "min_cgpa": 7.0,
                "max_active_backlogs": 0,
                "max_history_backlogs": 1,
                "eligible_degrees": ["B.Tech", "M.Tech", "MCA"],
                "eligible_branches": ["All Engineering Branches"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Advanced DSA", "AI/ML or Cloud Knowledge", "Full Stack Development", "SQL"],
                "selection_process": ["TCS NQT (National Qualifier Test)", "Advanced Coding Section", "Technical + HR Interview"],
                "package_lpa": "₹7.0 - ₹9.0 LPA (Prime) / ₹3.36 LPA (Ninja)",
                "source_url": "https://www.tcs.com/careers/entry-level",
                "last_verified_date": "2026-01-28",
                "notes": "TCS Prime (9 LPA) and Digital (7 LPA) available through elevated NQT percentile scoring."
            }
        ]
    },
    {
        "company_id": "infosys",
        "name": "Infosys",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/9/95/Infosys_logo.svg",
        "career_url": "https://www.infosys.com/careers.html",
        "description": "Global leader in next-generation digital services, enterprise cloud consulting, and technology operations.",
        "tier": "Core / Mass",
        "industry": "IT Consulting & Services",
        "roles": [
            {
                "role_name": "Specialist Programmer (SP) / DSE",
                "min_cgpa": 6.5,
                "max_active_backlogs": 0,
                "max_history_backlogs": 0,
                "eligible_degrees": ["B.Tech", "M.Tech"],
                "eligible_branches": ["CSE", "IT", "ECE", "EEE"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Competitive Programming", "Dynamic Programming", "Graph Theory", "Python / Java / C++"],
                "selection_process": ["InfyTQ / HackWithInfy / National Qualifier", "Advanced Coding Round (3 Hard DSA Problems)", "Technical Interview"],
                "package_lpa": "₹6.25 - ₹9.5 LPA",
                "source_url": "https://www.infosys.com/careers.html",
                "last_verified_date": "2026-02-08",
                "notes": "HackWithInfy winners get direct Specialist Programmer offers (9.5 LPA). General pool qualifies for Systems Engineer (3.6 LPA)."
            }
        ]
    },
    {
        "company_id": "cognizant",
        "name": "Cognizant",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/2/29/Cognizant_logo_2022.svg",
        "career_url": "https://careers.cognizant.com/in/en",
        "description": "Multinational information technology services and enterprise business consulting company.",
        "tier": "Core / Mass",
        "industry": "IT Services & Business Consulting",
        "roles": [
            {
                "role_name": "GenC Next / GenC Elevate Programmer",
                "min_cgpa": 6.5,
                "max_active_backlogs": 0,
                "max_history_backlogs": 1,
                "eligible_degrees": ["B.Tech", "MCA", "M.Tech"],
                "eligible_branches": ["CSE", "IT", "ECE", "EEE", "Mechanical"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Full Stack Web / Python / Java", "SQL & Relational Databases", "Problem Solving", "Cloud Awareness"],
                "selection_process": ["Skill-based Technical Assessment", "Coding Challenge (Medium DSA)", "Technical Interview", "HR Discussion"],
                "package_lpa": "₹6.75 - ₹9.0 LPA (Next) / ₹4.25 LPA (GenC)",
                "source_url": "https://careers.cognizant.com/in/en",
                "last_verified_date": "2026-01-30",
                "notes": "GenC Next tier offers 6.75 - 9.0 LPA for students clearing skill-based advanced coding rounds."
            }
        ]
    },
    {
        "company_id": "capgemini",
        "name": "Capgemini",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/9/9d/Capgemini_201x_logo.svg",
        "career_url": "https://www.capgemini.com/in-en/careers/",
        "description": "Global engineering, cloud transformation, enterprise software, and technology services corporation.",
        "tier": "Core / Mass",
        "industry": "IT & Engineering Services",
        "roles": [
            {
                "role_name": "Senior Analyst / Analyst",
                "min_cgpa": 6.0,
                "max_active_backlogs": 0,
                "max_history_backlogs": 1,
                "eligible_degrees": ["B.Tech", "M.Tech", "MCA"],
                "eligible_branches": ["All Engineering Branches"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Pseudocode Analysis", "English Communication", "Python / C++ / Java", "Game-based Aptitude"],
                "selection_process": ["Pseudocode & MCQ Assessment", "English Communication Test", "Game-Based Aptitude", "Coding Challenge", "Tech + HR Interview"],
                "package_lpa": "₹4.0 - ₹7.5 LPA",
                "source_url": "https://www.capgemini.com/in-en/careers/",
                "last_verified_date": "2026-02-02",
                "notes": "Senior Analyst profile (7.5 LPA) requires qualifying the high-difficulty coding round."
            }
        ]
    },
    {
        "company_id": "wipro",
        "name": "Wipro",
        "logo": "https://upload.wikimedia.org/wikipedia/commons/a/a0/Wipro_Primary_Logo_Color_RGB.svg",
        "career_url": "https://careers.wipro.com/",
        "description": "Leading technology services and consulting multinational focused on digital transformation and AI.",
        "tier": "Core / Mass",
        "industry": "IT Services & Consulting",
        "roles": [
            {
                "role_name": "Turbo Candidate / Project Engineer",
                "min_cgpa": 6.0,
                "max_active_backlogs": 0,
                "max_history_backlogs": 1,
                "eligible_degrees": ["B.Tech", "M.Tech", "5-Yr Integrated"],
                "eligible_branches": ["All Engineering Disciplines"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Core Java / Python / C++", "Logical Reasoning", "Basic Web Technologies", "Database Essentials"],
                "selection_process": ["National Talent Hunt (NTH) Aptitude + Essay", "Coding Assessment", "Technical Interview", "HR Discussion"],
                "package_lpa": "₹6.5 LPA (Turbo) / ₹3.5 LPA (Elite)",
                "source_url": "https://careers.wipro.com/careers-home/",
                "last_verified_date": "2026-02-04",
                "notes": "Elite candidates can upskill in Velocity program to upgrade their offer to Turbo (6.5 LPA)."
            }
        ]
    },
    {
        "company_id": "oracle",
        "name": "Oracle",
        "logo": "assets/companies/oracle.svg",
        "career_url": "https://www.oracle.com/careers/",
        "description": "Global database, cloud infrastructure (OCI), enterprise application software and engineered systems leader.",
        "tier": "Super Dream",
        "industry": "Enterprise Software & Cloud",
        "roles": [
            {
                "role_name": "Software Engineer (Server Technologies / OCI)",
                "min_cgpa": 7.5,
                "max_active_backlogs": 0,
                "max_history_backlogs": 0,
                "eligible_degrees": ["B.Tech", "M.Tech"],
                "eligible_branches": ["CSE", "IT", "ECE"],
                "graduation_years": [2025, 2026],
                "required_skills": ["C / C++ / Java", "OS Internals & Concurrency", "DBMS & SQL", "Data Structures"],
                "selection_process": ["Online Assessment (Coding + CS Core)", "Technical Interview 1", "Technical Interview 2", "Hiring Manager Round"],
                "package_lpa": "₹18 - ₹34 LPA",
                "source_url": "https://www.oracle.com/corporate/careers/students-grads/",
                "last_verified_date": "2026-02-15",
                "notes": "Rigorous focus on operating systems, concurrency, memory management, and databases."
            }
        ]
    },
    {
        "company_id": "ibm",
        "name": "IBM",
        "logo": "assets/companies/ibm.svg",
        "career_url": "https://www.ibm.com/careers",
        "description": "Pioneer in enterprise AI (watsonx), hybrid cloud (Red Hat), quantum computing, and consulting services.",
        "tier": "Dream",
        "industry": "Enterprise AI & Hybrid Cloud",
        "roles": [
            {
                "role_name": "Associate System Engineer / Software Developer",
                "min_cgpa": 6.5,
                "max_active_backlogs": 0,
                "max_history_backlogs": 1,
                "eligible_degrees": ["B.Tech", "M.Tech", "MCA"],
                "eligible_branches": ["CSE", "IT", "ECE", "EEE"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Python / Java", "Cloud & Microservices", "Data Structures", "Problem Solving"],
                "selection_process": ["Cognitive Ability Games", "Coding Assessment", "English Language Assessment", "Technical & HR Interview"],
                "package_lpa": "₹7.5 - ₹12 LPA",
                "source_url": "https://www.ibm.com/employment/",
                "last_verified_date": "2026-02-14",
                "notes": "Assessment evaluates agility, cognitive problem solving, and hands-on coding ability."
            }
        ]
    },
    {
        "company_id": "jpmorgan",
        "name": "JPMorgan Chase",
        "logo": "assets/companies/jpmorgan.svg",
        "career_url": "https://careers.jpmorgan.com/",
        "description": "Leading global financial services firm providing investment banking, asset management, and financial technology.",
        "tier": "Super Dream",
        "industry": "Fintech & Investment Banking",
        "roles": [
            {
                "role_name": "Software Engineer (SEP - Software Engineer Program)",
                "min_cgpa": 7.0,
                "max_active_backlogs": 0,
                "max_history_backlogs": 0,
                "eligible_degrees": ["B.Tech", "Dual Degree"],
                "eligible_branches": ["CSE", "IT", "ECE", "EE", "Mathematics & Computing"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Java / C++ / Python", "Object-Oriented Design", "DSA", "Distributed Systems Basics"],
                "selection_process": ["HireVue Coding Challenge", "Code for Good Hackathon", "Technical Interview", "Superday Final Round"],
                "package_lpa": "₹17 - ₹24 LPA",
                "source_url": "https://careers.jpmorgan.com/us/en/students/programs",
                "last_verified_date": "2026-02-10",
                "notes": "Code for Good 24-hour hackathon is the primary selection gateway for full-time offers."
            }
        ]
    },
    {
        "company_id": "goldman",
        "name": "Goldman Sachs",
        "logo": "assets/companies/goldman.svg",
        "career_url": "https://www.goldmansachs.com/careers/",
        "description": "Premier global investment banking, securities, and investment management firm with cutting-edge engineering.",
        "tier": "Super Dream",
        "industry": "Investment Banking & Quantitative Engineering",
        "roles": [
            {
                "role_name": "Engineering Analyst (Campus)",
                "min_cgpa": 7.0,
                "max_active_backlogs": 0,
                "max_history_backlogs": 0,
                "eligible_degrees": ["B.Tech", "M.Tech", "Dual Degree"],
                "eligible_branches": ["All Engineering Disciplines"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Advanced DSA", "Math & Probability", "C++ / Java", "System Design"],
                "selection_process": ["Aptitude & Math Assessment", "Advanced Technical Coding Round", "3-4 Technical Interviews", "HR Culture Round"],
                "package_lpa": "₹24 - ₹36 LPA",
                "source_url": "https://www.goldmansachs.com/careers/students/programs/",
                "last_verified_date": "2026-02-11",
                "notes": "High emphasis on mathematical rigor, data structures, and algorithmic complexity."
            }
        ]
    },
    {
        "company_id": "atlassian",
        "name": "Atlassian",
        "logo": "assets/companies/atlassian.svg",
        "career_url": "https://www.atlassian.com/company/careers",
        "description": "Enterprise collaboration and productivity software leader (Jira, Confluence, Trello, Bitbucket).",
        "tier": "Super Dream",
        "industry": "Collaboration Software & Cloud",
        "roles": [
            {
                "role_name": "Graduate Software Engineer",
                "min_cgpa": 7.5,
                "max_active_backlogs": 0,
                "max_history_backlogs": 0,
                "eligible_degrees": ["B.Tech", "M.Tech"],
                "eligible_branches": ["CSE", "IT", "ECE"],
                "graduation_years": [2025, 2026],
                "required_skills": ["Java / Kotlin / React / TypeScript", "REST APIs & Microservices", "Clean Code & Testing", "DSA"],
                "selection_process": ["Online Coding Assessment", "Pair Programming Technical Interview", "System Design / Craft Interview", "Values & Culture Fit Round"],
                "package_lpa": "₹38 - ₹55 LPA",
                "source_url": "https://www.atlassian.com/company/careers/students",
                "last_verified_date": "2026-02-09",
                "notes": "Pair programming round tests collaborative problem solving and clean, readable code structure."
            }
        ]
    }
]
