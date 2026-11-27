from backend.models.academic import SubjectRecord, SemesterRecord
from backend.models.student import Student

class RecommendationService:
    @classmethod
    def generate_academic_insights(cls, student_id):
        student = Student.query.get(student_id)
        if not student:
            return []

        subjects = SubjectRecord.query.filter_by(student_id=student_id).all()
        if not subjects:
            return []

        insights = []

        # 1. Academic Vulnerability Check (Low Course Marks < 60% — Purely Academic, Zero Attendance)
        low_score_subs = [s for s in subjects if s.max_marks > 0 and (s.total_marks / s.max_marks * 100) < 60.0]
        for s in low_score_subs:
            pct = (s.total_marks / s.max_marks * 100)
            insights.append({
                "id": f"academic_risk_{s.id}",
                "type": "alert",
                "icon": "fa-triangle-exclamation",
                "icon_color": "amber",
                "title": f"Course Priority Alert: {s.code} ({s.name})",
                "text": (
                    f"Your recorded score in {s.code} is currently {pct:.1f}% ({s.grade} grade). "
                    f"Focusing on end-term preparation and continuous assessment components is critical "
                    f"to prevent GPA degradation."
                ),
                "action_label": f"Review {s.code} Strategy"
            })

        # 2. High-Impact Credit Levers (4 Credit courses with highest SGPA leverage)
        high_credit_subs = [s for s in subjects if s.credits >= 4.0]
        for s in high_credit_subs:
            pct = (s.total_marks / s.max_marks * 100) if s.max_marks > 0 else 0
            if pct < 90.0:
                insights.append({
                    "id": f"credit_lever_{s.id}",
                    "type": "success",
                    "icon": "fa-bolt",
                    "icon_color": "green",
                    "title": f"High-Yield SGPA Lever: {s.code} ({s.credits:.0f} Credits)",
                    "text": (
                        f"{s.code} ({s.name}) carries {s.credits:.0f} credits. "
                        f"Securing an A+ or O grade in 4-credit courses produces more than double the SGPA impact "
                        f"compared to 2-credit labs."
                    ),
                    "action_label": f"Ask Gradebudy for {s.code} Strategy"
                })

        # 3. Target CGPA Roadmap & Mathematical Feasibility Check
        if student.target_cgpa > 0 and student.current_cgpa > 0:
            semesters = SemesterRecord.query.filter_by(student_id=student_id).all()
            total_earned_credits = sum(s.total_credits for s in semesters)
            upcoming_credits = 25.0 # default upcoming term credits
            total_target_credits = total_earned_credits + upcoming_credits
            
            target_pts = student.target_cgpa * total_target_credits
            current_pts = student.current_cgpa * total_earned_credits
            needed_sem_pts = target_pts - current_pts
            req_sgpa = (needed_sem_pts / upcoming_credits) if upcoming_credits > 0 else 0.0

            if req_sgpa > 10.0:
                max_possible = ((current_pts + (10.0 * upcoming_credits)) / total_target_credits) if total_target_credits > 0 else 10.0
                insights.append({
                    "id": "cgpa_infeasible",
                    "type": "alert",
                    "icon": "fa-triangle-exclamation",
                    "icon_color": "amber",
                    "title": f"Target CGPA {student.target_cgpa:.2f} is Mathematically Infeasible",
                    "text": (
                        f"Achieving {student.target_cgpa:.2f} CGPA requires an SGPA of {req_sgpa:.2f}, "
                        f"which exceeds the maximum 10.00 scale. With a perfect 10.00 SGPA, your maximum attainable CGPA is {max_possible:.2f}."
                    ),
                    "action_label": "Adjust Target to Max Achievable"
                })
            else:
                insights.append({
                    "id": "cgpa_roadmap",
                    "type": "info",
                    "icon": "fa-crosshairs",
                    "icon_color": "purple",
                    "title": f"Roadmap to Target {student.target_cgpa:.2f} CGPA",
                    "text": (
                        f"To reach your goal of {student.target_cgpa:.2f} CGPA from your current {student.current_cgpa:.2f}, "
                        f"you require an SGPA of {max(0.0, req_sgpa):.2f} across your upcoming {upcoming_credits:.0f} enrolled credits."
                    ),
                    "action_label": "View Required Grade Distribution"
                })

        # 4. Target Career Role Skill Recommendation
        if student.career_role:
            insights.append({
                "id": "career_role_insight",
                "type": "info",
                "icon": "fa-briefcase",
                "icon_color": "purple",
                "title": f"Career Alignment: {student.career_role}",
                "text": (
                    f"Your weekly timetable includes dedicated weekend labs targeting competencies in {student.career_role}. "
                    f"Maintain consistency in core subjects to keep your placement eligibility strong."
                ),
                "action_label": "View Role Schedule"
            })

        return insights

recommendation_service = RecommendationService()

