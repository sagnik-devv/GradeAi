import json
from backend.database.db import db
from backend.models.eligibility import Company, CompanyRequirement
from backend.models.student import Student
from backend.models.academic import SemesterRecord, SubjectRecord
from backend.integrations.company_data.company_requirements import COMPANY_RECRUITMENT_DATA

class EligibilityService:
    @classmethod
    def seed_companies_if_empty(cls):
        """Seeds verified placement requirements for Tier-1 companies hiring at LPU."""
        existing_map = {c.company_id: c for c in Company.query.all()}
        for c_data in COMPANY_RECRUITMENT_DATA:
            cid = c_data["company_id"]
            if cid not in existing_map:
                company = Company(
                    company_id=cid,
                    name=c_data["name"],
                    logo=c_data.get("logo", ""),
                    career_url=c_data.get("career_url", ""),
                    description=c_data.get("description", ""),
                    tier=c_data.get("tier", "Dream"),
                    industry=c_data.get("industry", "Technology")
                )
                db.session.add(company)
                db.session.flush()

                for r_data in c_data.get("roles", []):
                    req = CompanyRequirement(
                        company_id=company.id,
                        role_name=r_data.get("role_name", "Software Engineer"),
                        min_cgpa=float(r_data.get("min_cgpa", 7.0)),
                        max_active_backlogs=int(r_data.get("max_active_backlogs", 0)),
                        max_history_backlogs=int(r_data.get("max_history_backlogs", 0)),
                        eligible_degrees=json.dumps(r_data.get("eligible_degrees", ["B.Tech"])),
                        eligible_branches=json.dumps(r_data.get("eligible_branches", ["CSE", "IT"])),
                        graduation_years=json.dumps(r_data.get("graduation_years", [2025, 2026])),
                        required_skills=json.dumps(r_data.get("required_skills", ["DSA", "C++"])),
                        selection_process=json.dumps(r_data.get("selection_process", ["Technical Test", "Interview"])),
                        package_lpa=r_data.get("package_lpa", "₹12 - ₹20 LPA"),
                        source_url=r_data.get("source_url", ""),
                        last_verified_date=r_data.get("last_verified_date", "2026-02-01"),
                        notes=r_data.get("notes", "")
                    )
                    db.session.add(req)
            else:
                comp = existing_map[cid]
                if c_data.get("logo"):
                    comp.logo = c_data["logo"]

        db.session.commit()

    @classmethod
    def get_student_academic_profile(cls, student_id):
        student = Student.query.get(student_id)
        if not student:
            return {
                "name": "Student",
                "cgpa": 0.0,
                "current_semester": 3,
                "degree": "B.Tech",
                "branch": "CSE",
                "active_backlogs": 0,
                "history_backlogs": 0,
                "graduation_year": 2025,
                "skills": ["C++", "Python", "Data Structures", "SQL"]
            }

        # Check for any subjects with F grade to determine active/history backlogs
        backlog_subjects = SubjectRecord.query.filter_by(student_id=student.id, grade="F").all()
        # Active backlogs are F grade in previous completed semesters
        active_backlogs = len([s for s in backlog_subjects if s.semester and s.semester.semester_number < student.current_semester])

        # Extract branch from program string (e.g. 'B.Tech (CSE - AI and ML)' -> 'CSE')
        branch = "CSE"
        prog = (student.program or "").upper()
        if "IT" in prog and "CSE" not in prog:
            branch = "IT"
        elif "ECE" in prog:
            branch = "ECE"
        elif "MECH" in prog:
            branch = "Mechanical"

        career_profile = student.career_profile
        skills = career_profile.get_skills() if career_profile else ["C++", "Python", "Data Structures", "SQL"]

        from backend.services.academic_service import academic_service
        verified_cgpa = academic_service.get_student_cgpa(student.id)
        return {
            "name": student.name,
            "cgpa": verified_cgpa,
            "current_semester": student.current_semester or 3,
            "degree": "B.Tech",
            "branch": branch,
            "program_full": student.program or "B.Tech (CSE - AI and ML)",
            "active_backlogs": active_backlogs,
            "history_backlogs": active_backlogs,
            "graduation_year": student.admission_year + 4 if student.admission_year else 2026,
            "skills": skills
        }

    @classmethod
    def list_companies(cls):
        cls.seed_companies_if_empty()
        companies = Company.query.all()
        return [c.to_dict() for c in companies]

    @classmethod
    def get_company(cls, company_id):
        cls.seed_companies_if_empty()
        company = Company.query.filter((Company.id == company_id) | (Company.company_id == str(company_id))).first()
        return company.to_dict() if company else None

    @classmethod
    def evaluate_eligibility(cls, student_profile, requirement):
        """
        Evaluates a single company requirement against student academic profile.
        Returns outcome: 'Eligible', 'Conditionally Eligible', or 'Not Eligible'
        along with parameter-by-parameter breakdown and gap recommendations.
        """
        reasons = []
        is_eligible = True
        is_conditional = False

        student_cgpa = student_profile["cgpa"]
        min_cgpa = requirement.min_cgpa
        cgpa_passed = (student_cgpa >= min_cgpa)
        cgpa_gap = max(0.0, round(min_cgpa - student_cgpa, 2))

        if not cgpa_passed:
            is_eligible = False
            reasons.append(f"Current CGPA ({student_cgpa:.2f}) is below minimum requirement ({min_cgpa:.2f}). Gap: {cgpa_gap:.2f}")
        else:
            reasons.append(f"CGPA Requirement Satisfied: {student_cgpa:.2f} >= {min_cgpa:.2f}")

        # Backlogs Check
        active_bl = student_profile["active_backlogs"]
        max_bl = requirement.max_active_backlogs
        backlog_passed = (active_bl <= max_bl)
        if not backlog_passed:
            is_eligible = False
            reasons.append(f"Active backlogs ({active_bl}) exceed permitted maximum ({max_bl}).")
        else:
            reasons.append(f"Backlog Criteria Satisfied: {active_bl} active backlogs (Max allowed: {max_bl}).")

        # Branch Check
        eligible_branches = requirement.get_json_field("eligible_branches", ["All"])
        student_branch = student_profile["branch"]
        branch_passed = (
            any("all" in str(b).lower() for b in eligible_branches) or
            any(student_branch.lower() in str(b).lower() for b in eligible_branches)
        )
        if not branch_passed:
            is_eligible = False
            reasons.append(f"Branch '{student_branch}' is not in eligible branches ({', '.join(eligible_branches)}).")
        else:
            reasons.append(f"Branch Eligibility Confirmed: {student_branch} matches {', '.join(eligible_branches)}.")

        # Degree Check
        eligible_degrees = requirement.get_json_field("eligible_degrees", ["B.Tech"])
        student_degree = student_profile["degree"]
        degree_passed = any(student_degree.lower() in d.lower() for d in eligible_degrees)
        if not degree_passed:
            is_eligible = False
            reasons.append(f"Degree '{student_degree}' does not match ({', '.join(eligible_degrees)}).")
        else:
            reasons.append(f"Degree Confirmed: {student_degree}.")

        # Skills Check
        req_skills = requirement.get_json_field("required_skills", [])
        student_skills = [s.lower() for s in student_profile.get("skills", [])]
        matched_skills = [s for s in req_skills if any(s.lower() in sk for sk in student_skills)]
        missing_skills = [s for s in req_skills if s not in matched_skills]

        # Determine overall outcome
        if is_eligible:
            if missing_skills and len(missing_skills) > (len(req_skills) // 2):
                status = "Conditionally Eligible"
                status_desc = "Academic criteria satisfied, but critical technical skills need verification before interview rounds."
            else:
                status = "Eligible"
                status_desc = "You satisfy all mandatory placement drive criteria for this role."
        else:
            status = "Not Eligible"
            status_desc = "One or more mandatory recruitment criteria are not met."

        # Compute SGPA roadmap to bridge CGPA gap
        sgpa_roadmap = None
        if not cgpa_passed:
            curr_sem = student_profile.get("current_semester", 3)
            # Formula: Target CGPA = (Current CGPA * Earned Credits + Required SGPA * Next Credits) / Total
            # For Semester 3: 45 earned credits, 25 upcoming credits
            earned_cr = 45.0 if curr_sem == 3 else (18.0 if curr_sem == 2 else 70.0)
            next_cr = 25.0
            num = (min_cgpa * (earned_cr + next_cr)) - (student_cgpa * earned_cr)
            req_sgpa = num / next_cr
            is_achievable = req_sgpa <= 10.0
            sgpa_roadmap = {
                "required_sgpa": round(req_sgpa, 2) if is_achievable else "> 10.00",
                "is_achievable": is_achievable,
                "strategy": f"Scoring an SGPA of {req_sgpa:.2f} in your upcoming semester will raise your cumulative CGPA to exactly {min_cgpa:.2f}." if is_achievable else f"A single semester cannot bridge the {cgpa_gap:.2f} CGPA gap; maintain 8.5+ over the next 2 semesters."
            }

        return {
            "status": status,
            "status_desc": status_desc,
            "cgpa_passed": cgpa_passed,
            "cgpa_gap": cgpa_gap,
            "min_cgpa": min_cgpa,
            "student_cgpa": student_cgpa,
            "backlog_passed": backlog_passed,
            "branch_passed": branch_passed,
            "degree_passed": degree_passed,
            "reasons": reasons,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "sgpa_roadmap": sgpa_roadmap
        }

    @classmethod
    def check_all_eligibility(cls, student_id):
        cls.seed_companies_if_empty()
        student_profile = cls.get_student_academic_profile(student_id)
        companies = Company.query.all()

        results = []
        for c in companies:
            c_dict = c.to_dict()
            evaluated_roles = []
            for r in c.requirements.all():
                eval_res = cls.evaluate_eligibility(student_profile, r)
                eval_res["role_name"] = r.role_name
                eval_res["package_lpa"] = r.package_lpa
                eval_res["source_url"] = r.source_url
                eval_res["last_verified_date"] = r.last_verified_date
                evaluated_roles.append(eval_res)

            # Company overall status is the best status among its roles
            overall_status = "Not Eligible"
            if any(role["status"] == "Eligible" for role in evaluated_roles):
                overall_status = "Eligible"
            elif any(role["status"] == "Conditionally Eligible" for role in evaluated_roles):
                overall_status = "Conditionally Eligible"

            c_dict["overall_status"] = overall_status
            c_dict["evaluated_roles"] = evaluated_roles
            results.append(c_dict)

        # Sort: Eligible first, then Conditionally Eligible, then Not Eligible
        status_rank = {"Eligible": 0, "Conditionally Eligible": 1, "Not Eligible": 2}
        results.sort(key=lambda x: status_rank.get(x["overall_status"], 3))

        return {
            "student_profile": student_profile,
            "results": results
        }

    @classmethod
    def compare_companies(cls, student_id, company_ids=None):
        cls.seed_companies_if_empty()
        student_profile = cls.get_student_academic_profile(student_id)
        q = Company.query
        if company_ids:
            q = q.filter(Company.company_id.in_(company_ids) | Company.id.in_(company_ids))
        companies = q.all()

        matrix = []
        for c in companies:
            req = c.requirements.first()
            if not req:
                continue
            evaluation = cls.evaluate_eligibility(student_profile, req)
            matrix.append({
                "company_id": c.company_id,
                "company_name": c.name,
                "tier": c.tier,
                "package_lpa": req.package_lpa,
                "required_cgpa": req.min_cgpa,
                "student_cgpa": student_profile["cgpa"],
                "cgpa_status": "Passed" if evaluation["cgpa_passed"] else f"Gap: -{evaluation['cgpa_gap']:.2f}",
                "backlog_criteria": f"Max {req.max_active_backlogs} Active",
                "backlog_status": "Passed" if evaluation["backlog_passed"] else "Failed",
                "branch_eligibility": ", ".join(req.get_json_field("eligible_branches", ["All"])),
                "branch_status": "Passed" if evaluation["branch_passed"] else "Ineligible",
                "overall_status": evaluation["status"]
            })

        return {
            "student_profile": student_profile,
            "comparison_matrix": matrix
        }

eligibility_service = EligibilityService()
