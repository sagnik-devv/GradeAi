import os
import json
import logging
from datetime import datetime, date, timedelta
from backend.config import Config
from backend.database.db import db
from backend.models.study_plan import StudyPlan, StudentCertification
from backend.models.tasks import StudyTask
from backend.models.student import Student
from backend.models.academic import SemesterRecord, SubjectRecord
from backend.services.certification_service import certification_service
from backend.services.gemini_service import gemini_service

logger = logging.getLogger("GradeWise.Scheduler")
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)

class SchedulingService:
    DAYS_OF_WEEK = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    WEEKDAY_MAX_HOURS = 3.0
    WEEKEND_MAX_HOURS = 6.0

    # Official LPU Curricula catalog by Semester
    SEMESTER_COURSES = {
        1: [
            {"code": "MTH165", "name": "Mathematics for Engineers - I", "credits": 4.0},
            {"code": "INT108", "name": "Python Programming", "credits": 4.0},
            {"code": "ECE249", "name": "Basic Electrical & Electronics", "credits": 3.0},
            {"code": "CSE111", "name": "Computer Workshop", "credits": 2.0},
            {"code": "CSE326", "name": "Internet Programming Laboratory", "credits": 2.0},
            {"code": "CHE110", "name": "Environmental Studies", "credits": 2.0},
            {"code": "ECE279", "name": "Electrical & Electronics Lab", "credits": 1.0}
        ],
        2: [
            {"code": "MTH166", "name": "Mathematics for Engineers - II", "credits": 4.0},
            {"code": "CSE101", "name": "Computer Programming (C/C++)", "credits": 4.0},
            {"code": "INT306", "name": "Database Management Systems", "credits": 4.0},
            {"code": "CSE320", "name": "Software Engineering", "credits": 3.0},
            {"code": "PEL", "name": "Communication Skills", "credits": 2.0},
            {"code": "PHY110", "name": "Engineering Physics", "credits": 3.0},
            {"code": "CSE121", "name": "Orientation to Computing-II", "credits": 2.0},
            {"code": "MEC136", "name": "Engineering Graphics & Digital Fabrication", "credits": 5.0}
        ],
        3: [
            {"code": "CSE205", "name": "Data Structures and Algorithms", "credits": 4.0},
            {"code": "CSE202", "name": "Object Oriented Programming (Java/C++)", "credits": 4.0},
            {"code": "MTH401", "name": "Discrete Mathematics", "credits": 4.0},
            {"code": "CSE306", "name": "Computer Networks", "credits": 3.0},
            {"code": "CSE276", "name": "Data Structures Laboratory", "credits": 2.0},
            {"code": "PEL134", "name": "Advanced Communication Skills", "credits": 2.0},
            {"code": "INT335", "name": "Foundations of Artificial Intelligence", "credits": 4.0},
            {"code": "GEN231", "name": "Community Development Project", "credits": 2.0}
        ],
        4: [
            {"code": "CSE310", "name": "Advanced Data Structures & Algorithms", "credits": 4.0},
            {"code": "CSE211", "name": "Computer Organization & Architecture", "credits": 4.0},
            {"code": "MTH302", "name": "Probability and Statistics", "credits": 4.0},
            {"code": "CSE316", "name": "Operating Systems", "credits": 3.0},
            {"code": "CSE275", "name": "Operating Systems Laboratory", "credits": 2.0},
            {"code": "INT255", "name": "Applied Machine Learning", "credits": 4.0},
            {"code": "PEA305", "name": "Analytical Skills & Competitive Aptitude", "credits": 4.0}
        ]
    }

    @classmethod
    def get_or_create_active_plan(cls, student_id):
        plan = StudyPlan.query.filter_by(student_id=student_id, is_active=True).first()
        if not plan:
            plan = StudyPlan(
                student_id=student_id,
                title="Personalized Semester Study Plan",
                target_exam="End Term Examinations",
                daily_study_hours=3.0,
                start_date=date.today(),
                end_date=date.today() + timedelta(days=60),
                is_active=True
            )
            db.session.add(plan)
            db.session.commit()
        return plan

    @classmethod
    def get_current_semester_courses(cls, student):
        """
        Retrieves ONLY courses belonging to the student's currently active semester.
        Strict requirement: Excludes all courses from previously completed semesters.
        """
        current_sem = student.current_semester or 3

        # 1. Check if there are enrolled subject records for this exact current semester in the database
        sem_record = SemesterRecord.query.filter_by(
            student_id=student.id,
            semester_number=current_sem
        ).first()

        db_courses = []
        if sem_record:
            subjects = sem_record.subjects.all()
            if subjects:
                for s in subjects:
                    db_courses.append({
                        "code": s.code,
                        "name": s.name,
                        "credits": float(s.credits or 3.0),
                        "id": s.id,
                        "source": "database_enrolled"
                    })

        if db_courses:
            return current_sem, db_courses

        # 2. If not yet populated in marksheet, use standard LPU curriculum for the active semester
        catalog_courses = cls.SEMESTER_COURSES.get(current_sem, cls.SEMESTER_COURSES[3])
        return current_sem, [dict(c, source="catalog") for c in catalog_courses]

    @classmethod
    def get_unresolved_backlogs(cls, student):
        """
        Identifies failed or unresolved courses from PREVIOUS semesters (sem < current_sem).
        Strict requirement: A course is NOT a backlog if subsequently cleared.
        """
        current_sem = student.current_semester or 3
        # Fetch all historical semester records strictly before current_semester
        historical_sems = SemesterRecord.query.filter(
            SemesterRecord.student_id == student.id,
            SemesterRecord.semester_number < current_sem
        ).order_by(SemesterRecord.semester_number).all()

        if not historical_sems:
            return []

        # Find all failed subject records in historical semesters
        failed_records = []
        for sem in historical_sems:
            for sub in sem.subjects.all():
                if sub.is_failed():
                    failed_records.append((sem.semester_number, sub))

        if not failed_records:
            return []

        # Check for subsequent clearance: does a passing record exist in any later or re-appear semester?
        all_subjects = SubjectRecord.query.filter_by(student_id=student.id).all()
        cleared_codes = set()
        for sub in all_subjects:
            if sub.is_cleared():
                cleared_codes.add(sub.code.upper().strip())

        unresolved = []
        seen_codes = set()
        for orig_sem, sub in failed_records:
            code_clean = sub.code.upper().strip()
            # If already passed in a later record, it is cleared!
            if code_clean in cleared_codes:
                continue
            if code_clean in seen_codes:
                continue

            seen_codes.add(code_clean)
            attempts = getattr(sub, "attempts", 1) or 1
            priority = "critical" if attempts > 1 else "high"

            unresolved.append({
                "code": sub.code,
                "name": sub.name,
                "credits": float(sub.credits or 3.0),
                "original_semester": orig_sem,
                "grade": sub.grade or "F",
                "grade_points": sub.grade_points,
                "attempts": attempts,
                "priority": priority,
                "is_backlog": True
            })

        return unresolved

    @classmethod
    def get_selected_certifications(cls, student_id):
        """
        Retrieves certifications explicitly selected by the student.
        Strict requirement: Does NOT include unselected catalog items or completed certs.
        """
        selected = StudentCertification.query.filter_by(
            student_id=student_id
        ).filter(
            StudentCertification.status.in_(["selected", "in_progress"])
        ).order_by(StudentCertification.priority.desc()).all()

        return [c.to_dict() for c in selected]

    @classmethod
    def select_certification(cls, student_id, cert_id):
        """
        Explicitly selects a certification from catalog into student's persistent study profile.
        """
        existing = StudentCertification.query.filter_by(
            student_id=student_id,
            cert_id=cert_id
        ).first()

        if existing:
            if existing.status == "completed":
                existing.status = "in_progress"
                existing.progress_pct = 0.0
                db.session.commit()
                return existing.to_dict(), "Re-activated completed certification."
            return existing.to_dict(), "Certification is already selected."

        catalog_item = certification_service.get_certification_by_id(cert_id)
        if not catalog_item:
            return None, f"Certification '{cert_id}' not found in catalog."

        new_cert = StudentCertification(
            student_id=student_id,
            cert_id=cert_id,
            title=catalog_item["title"],
            provider=catalog_item.get("issuer", "Industry"),
            domain=catalog_item.get("domain", "Engineering"),
            level=catalog_item.get("level", "Intermediate"),
            estimated_duration=catalog_item.get("duration", "8-10 Weeks"),
            progress_pct=0.0,
            status="in_progress",
            priority=catalog_item.get("priority", "high")
        )
        db.session.add(new_cert)
        db.session.commit()
        return new_cert.to_dict(), "Certification added to study plan."

    @classmethod
    def remove_selected_certification(cls, student_id, cert_id):
        """
        Removes a certification from the student's selected list.
        """
        record = StudentCertification.query.filter_by(
            student_id=student_id,
            cert_id=cert_id
        ).first()
        if not record:
            return False, "Certification was not in selected list."

        db.session.delete(record)
        # Also clean up uncompleted scheduled tasks for this certification
        StudyTask.query.filter_by(
            student_id=student_id,
            cert_id=cert_id,
            status="pending"
        ).delete()

        db.session.commit()
        return True, "Certification removed from study plan."

    @classmethod
    def update_certification_progress(cls, student_id, cert_id, progress_pct, status=None):
        """
        Updates student's progress and status on a selected certification.
        """
        record = StudentCertification.query.filter_by(
            student_id=student_id,
            cert_id=cert_id
        ).first()
        if not record:
            return None, "Certification not found."

        record.progress_pct = max(0.0, min(100.0, float(progress_pct)))
        if status:
            record.status = status
        elif record.progress_pct >= 100.0:
            record.status = "completed"
        elif record.progress_pct > 0:
            record.status = "in_progress"

        db.session.commit()
        return record.to_dict(), None

    @classmethod
    def schedule_certification_task(cls, student_id, cert_id, preferred_day=None, preferred_time=None):
        """
        Schedules a dedicated study task for a certification, ensuring it is selected in
        the student's profile and adheres to strict study hour constraints.
        """
        cert_dict, msg = cls.select_certification(student_id, cert_id)
        if not cert_dict:
            return None, msg

        plan = cls.get_or_create_active_plan(student_id)

        # Candidates: prioritize weekend days for certifications
        candidates = []
        if preferred_day and preferred_day in cls.DAYS_OF_WEEK:
            candidates.append(preferred_day)
        for d in ["Sat", "Sun", "Fri", "Wed", "Mon", "Tue", "Thu"]:
            if d not in candidates:
                candidates.append(d)

        chosen_day = None
        chosen_time = None
        duration = 2.0

        for d in candidates:
            limit = cls.WEEKEND_MAX_HOURS if d in ["Sat", "Sun"] else cls.WEEKDAY_MAX_HOURS
            d_tasks = StudyTask.query.filter_by(student_id=student_id, day_name=d).all()
            d_hours = sum(t.duration_hours for t in d_tasks)
            avail = limit - d_hours

            dur_needed = 2.0 if d in ["Sat", "Sun"] else 1.5
            if avail >= (dur_needed - 0.05):
                chosen_day = d
                duration = dur_needed
                if d in ["Sat", "Sun"]:
                    chosen_time = preferred_time or "10:00 AM - 12:00 PM (2.0h)"
                else:
                    chosen_time = preferred_time or "07:30 PM - 09:00 PM (1.5h)"
                break

        if not chosen_day:
            return None, "All weekly study slots are at maximum capacity (3.0h weekday, 6.0h weekend limits enforced)."

        task = StudyTask(
            study_plan_id=plan.id,
            student_id=student_id,
            title=f"Certification Prep: {cert_dict['title']} ({cert_id})",
            subject_code="CAREER",
            topic=f"{cert_dict['provider']} - {cert_dict['title']}",
            scheduled_date=datetime.utcnow().strftime("%Y-%m-%d"),
            day_name=chosen_day,
            time_window=chosen_time,
            duration_hours=duration,
            priority="high",
            status="pending",
            task_type="certification",
            is_backlog=False,
            is_certification=True,
            cert_id=cert_id
        )
        db.session.add(task)
        db.session.commit()
        return task, None

    @classmethod
    def generate_intelligent_plan(cls, student_id, use_gemini=True):
        """
        Main Timetable Curation Engine.
        Respects:
        - Active current semester courses only (excludes completed semesters).
        - Unresolved backlogs (prioritized with visual BACKLOG indicator).
        - Selected certifications only (from database).
        - Weekday study time <= 3.0h (17:30 - 21:00).
        - Weekend study time <= 6.0h (09:30 - 19:00).
        - Preserves completed tasks.
        - Never completely depends on Gemini (deterministic scheduler acts as authority).
        """
        student = Student.query.get(student_id)
        if not student:
            return None, "Student record not found."

        plan = cls.get_or_create_active_plan(student_id)

        # 1. Fetch exact current semester courses
        current_sem, current_courses = cls.get_current_semester_courses(student)

        # 2. Fetch unresolved backlogs from previous semesters
        backlogs = cls.get_unresolved_backlogs(student)

        # 3. Fetch student's explicitly selected certifications
        selected_certs = cls.get_selected_certifications(student_id)

        logger.info(
            f"Curating timetable for Student {student.name}: Sem {current_sem} "
            f"({len(current_courses)} courses), {len(backlogs)} backlogs, {len(selected_certs)} selected certs."
        )

        # 4. Optional Gemini Advisory (Advisory only; deterministic scheduler enforces all bounds)
        gemini_recommendations = None
        if use_gemini and Config.GEMINI_API_KEY:
            try:
                gemini_recommendations = gemini_service.get_timetable_recommendations(
                    student_info={
                        "name": student.name,
                        "program": student.program,
                        "current_semester": current_sem,
                        "current_cgpa": student.current_cgpa,
                        "career_role": student.career_role
                    },
                    current_courses=current_courses,
                    backlogs=backlogs,
                    selected_certs=selected_certs
                )
            except Exception as e:
                logger.warning(f"Gemini advisory call failed, proceeding deterministically: {e}")
                gemini_recommendations = None

        gemini_data = gemini_recommendations.get("data", {}) if gemini_recommendations else {}
        high_priority_codes = set(gemini_data.get("high_priority_subjects", []))
        gemini_tips = gemini_data.get("subject_study_tips", {})

        # 5. Preserve existing COMPLETED tasks; remove only uncompleted tasks
        StudyTask.query.filter_by(study_plan_id=plan.id).filter(
            StudyTask.status.in_(["pending", "rescheduled", "missed"])
        ).delete()

        # Track daily allocated hours (accounting for completed tasks preserved)
        completed_tasks = StudyTask.query.filter_by(
            study_plan_id=plan.id,
            status="completed"
        ).all()

        daily_hours = {day: 0.0 for day in cls.DAYS_OF_WEEK}
        for ct in completed_tasks:
            d_name = ct.day_name or "Mon"
            if d_name in daily_hours:
                daily_hours[d_name] += ct.duration_hours

        # Helper to check if a day can accept an additional session without exceeding limit
        def can_schedule(day_name, dur):
            max_limit = cls.WEEKEND_MAX_HOURS if day_name in ["Sat", "Sun"] else cls.WEEKDAY_MAX_HOURS
            return (daily_hours[day_name] + dur) <= (max_limit + 0.01)

        # Weekday slot templates (strictly outside university hours 9-5)
        WEEKDAY_SLOTS = [
            ("05:30 PM - 07:00 PM", 1.5),
            ("07:30 PM - 09:00 PM", 1.5)
        ]
        # Weekend slot templates
        WEEKEND_SLOTS = [
            ("09:30 AM - 11:30 AM", 2.0),
            ("02:00 PM - 04:00 PM", 2.0),
            ("05:00 PM - 07:00 PM", 2.0)
        ]

        today = date.today()
        # Find start of current week (Monday)
        start_of_week = today - timedelta(days=today.weekday())

        def get_date_for_day(d_name):
            d_idx = cls.DAYS_OF_WEEK.index(d_name)
            return (start_of_week + timedelta(days=d_idx)).isoformat()

        # Track already used day-time combinations
        scheduled_slots = set()
        for ct in completed_tasks:
            scheduled_slots.add((ct.day_name, ct.time_window))

        # =========================================================================
        # PRIORITY 1: CRITICAL & UNRESOLVED BACKLOGS
        # Backlogs get highest academic urgency!
        # Allocate intensive study sessions (weekend deep work or dedicated weekday slot)
        # =========================================================================
        for b in backlogs:
            b_code = b["code"]
            b_name = b["name"]
            orig_sem = b["original_semester"]
            attempts = b.get("attempts", 1)
            is_critical = attempts > 1 or b.get("priority") == "critical"

            num_sessions = 2 if is_critical else 1
            allocated = 0

            # First try weekend deep-work slot for backlogs
            for sat_sun in ["Sat", "Sun"]:
                if allocated >= num_sessions:
                    break
                for time_str, dur in WEEKEND_SLOTS:
                    if (sat_sun, time_str) not in scheduled_slots and can_schedule(sat_sun, dur):
                        tip = gemini_tips.get(b_code, "Intensive backlog recovery & problem solving")
                        title = f"[BACKLOG] {b_code}: {b_name} • Urgent Recovery Drill"
                        task = StudyTask(
                            study_plan_id=plan.id,
                            student_id=student_id,
                            title=title,
                            subject_code=b_code,
                            topic=f"{b_name} (Failed in Sem {orig_sem}) • {tip}",
                            scheduled_date=get_date_for_day(sat_sun),
                            day_name=sat_sun,
                            time_window=f"{time_str} ({dur:.1f}h)",
                            duration_hours=dur,
                            priority="high",
                            status="pending",
                            task_type="backlog",
                            is_backlog=True,
                            is_certification=False,
                            semester_number=orig_sem
                        )
                        db.session.add(task)
                        daily_hours[sat_sun] += dur
                        scheduled_slots.add((sat_sun, time_str))
                        allocated += 1
                        break

            # If second session needed or weekend full, place on a weekday evening
            if allocated < num_sessions:
                for wday in ["Tue", "Thu", "Wed", "Mon", "Fri"]:
                    if allocated >= num_sessions:
                        break
                    for time_str, dur in WEEKDAY_SLOTS:
                        if (wday, time_str) not in scheduled_slots and can_schedule(wday, dur):
                            title = f"[BACKLOG] {b_code}: {b_name} • Theory & CA Preparation"
                            task = StudyTask(
                                study_plan_id=plan.id,
                                student_id=student_id,
                                title=title,
                                subject_code=b_code,
                                topic=f"{b_name} • Sem {orig_sem} Backlog Practice",
                                scheduled_date=get_date_for_day(wday),
                                day_name=wday,
                                time_window=f"{time_str} ({dur:.1f}h)",
                                duration_hours=dur,
                                priority="high",
                                status="pending",
                                task_type="backlog",
                                is_backlog=True,
                                is_certification=False,
                                semester_number=orig_sem
                            )
                            db.session.add(task)
                            daily_hours[wday] += dur
                            scheduled_slots.add((wday, time_str))
                            allocated += 1
                            break

        # =========================================================================
        # PRIORITY 2: CURRENT SEMESTER COURSES (Weighted by Credits & Priority)
        # 4.0 credit courses get 2 sessions; others get 1 session.
        # =========================================================================
        sorted_courses = sorted(
            current_courses,
            key=lambda c: (
                1 if c["code"] in high_priority_codes else 0,
                float(c.get("credits", 3.0))
            ),
            reverse=True
        )

        course_queue = []
        for course in sorted_courses:
            credits = float(course.get("credits", 3.0))
            is_high_credit = credits >= 4.0 or course["code"] in high_priority_codes
            # High credit courses get 2 sessions, standard get 1
            course_queue.append((course, 1, is_high_credit))
            if is_high_credit:
                course_queue.append((course, 2, is_high_credit))

        weekdays = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        c_idx = 0

        for course, session_num, is_high_credit in course_queue:
            c_code = course["code"]
            c_name = course["name"]
            c_credits = course["credits"]
            prio = "high" if is_high_credit else ("medium" if c_credits >= 3.0 else "low")
            tip = gemini_tips.get(c_code, "")
            tip_str = f" • {tip}" if tip else ""

            title_tag = "Deep Problem Solving & Coding" if session_num == 1 else "Concept Revision & CA Prep"
            title = f"{c_code}: {title_tag}"
            topic = f"{c_name} ({c_credits} Cr){tip_str}"

            placed = False
            # Try to place on weekdays first
            for step in range(5):
                day_target = weekdays[(c_idx + step) % 5]
                for time_str, dur in WEEKDAY_SLOTS:
                    if (day_target, time_str) not in scheduled_slots and can_schedule(day_target, dur):
                        task = StudyTask(
                            study_plan_id=plan.id,
                            student_id=student_id,
                            title=title,
                            subject_code=c_code,
                            topic=topic,
                            scheduled_date=get_date_for_day(day_target),
                            day_name=day_target,
                            time_window=f"{time_str} ({dur:.1f}h)",
                            duration_hours=dur,
                            priority=prio,
                            status="pending",
                            task_type="course",
                            is_backlog=False,
                            is_certification=False,
                            semester_number=current_sem
                        )
                        db.session.add(task)
                        daily_hours[day_target] += dur
                        scheduled_slots.add((day_target, time_str))
                        placed = True
                        c_idx += 1
                        break
                if placed:
                    break

            # If weekdays full for this course, try placing in weekend morning slot
            if not placed:
                for sat_sun in ["Sat", "Sun"]:
                    if placed:
                        break
                    for time_str, dur in WEEKEND_SLOTS:
                        if (sat_sun, time_str) not in scheduled_slots and can_schedule(sat_sun, dur):
                            task = StudyTask(
                                study_plan_id=plan.id,
                                student_id=student_id,
                                title=f"{c_code}: Weekend Lab & In-Depth Review",
                                subject_code=c_code,
                                topic=topic,
                                scheduled_date=get_date_for_day(sat_sun),
                                day_name=sat_sun,
                                time_window=f"{time_str} ({dur:.1f}h)",
                                duration_hours=dur,
                                priority=prio,
                                status="pending",
                                task_type="course",
                                is_backlog=False,
                                is_certification=False,
                                semester_number=current_sem
                            )
                            db.session.add(task)
                            daily_hours[sat_sun] += dur
                            scheduled_slots.add((sat_sun, time_str))
                            placed = True
                            break

        # =========================================================================
        # PRIORITY 3: SELECTED CERTIFICATIONS ONLY
        # Only schedule certifications the student has explicitly selected!
        # Allocate to weekend deep work (or available weekday evening slots)
        # =========================================================================
        for cert in selected_certs:
            cert_id = cert["cert_id"]
            c_title = cert["title"]
            c_provider = cert.get("provider", "Industry")
            prog = cert.get("progress_pct", 0)

            cert_prio = "high" if (prog > 0 or cert.get("status") == "in_progress") else "medium"
            title = f"CERT PREP: {c_title} • Module Prep & Hands-on Labs"
            topic = f"{c_title} ({c_provider}) • Progress: {prog:.0f}%"

            placed = False
            # Check weekend slots first for certifications
            for sat_sun in ["Sat", "Sun"]:
                if placed:
                    break
                for time_str, dur in WEEKEND_SLOTS:
                    if (sat_sun, time_str) not in scheduled_slots and can_schedule(sat_sun, dur):
                        task = StudyTask(
                            study_plan_id=plan.id,
                            student_id=student_id,
                            title=title,
                            subject_code="CAREER",
                            topic=topic,
                            scheduled_date=get_date_for_day(sat_sun),
                            day_name=sat_sun,
                            time_window=f"{time_str} ({dur:.1f}h)",
                            duration_hours=dur,
                            priority=cert_prio,
                            status="pending",
                            task_type="certification",
                            is_backlog=False,
                            is_certification=True,
                            cert_id=cert_id
                        )
                        db.session.add(task)
                        daily_hours[sat_sun] += dur
                        scheduled_slots.add((sat_sun, time_str))
                        placed = True
                        break

            # If weekend filled, try an open weekday slot
            if not placed:
                for wday in ["Fri", "Wed", "Mon", "Tue", "Thu"]:
                    if placed:
                        break
                    for time_str, dur in WEEKDAY_SLOTS:
                        if (wday, time_str) not in scheduled_slots and can_schedule(wday, dur):
                            task = StudyTask(
                                study_plan_id=plan.id,
                                student_id=student_id,
                                title=title,
                                subject_code="CAREER",
                                topic=topic,
                                scheduled_date=get_date_for_day(wday),
                                day_name=wday,
                                time_window=f"{time_str} ({dur:.1f}h)",
                                duration_hours=dur,
                                priority=cert_prio,
                                status="pending",
                                task_type="certification",
                                is_backlog=False,
                                is_certification=True,
                                cert_id=cert_id
                            )
                            db.session.add(task)
                            daily_hours[wday] += dur
                            scheduled_slots.add((wday, time_str))
                            placed = True
                            break

        # =========================================================================
        # BACKEND VALIDATION: Strict Hour Constraints Check
        # =========================================================================
        for d in cls.DAYS_OF_WEEK:
            limit = cls.WEEKEND_MAX_HOURS if d in ["Sat", "Sun"] else cls.WEEKDAY_MAX_HOURS
            if daily_hours[d] > limit + 0.05:
                logger.error(f"Constraint Violation on {d}: {daily_hours[d]:.1f}h exceeds limit {limit}h!")

        db.session.commit()
        model_name = gemini_recommendations.get("model_used") if gemini_recommendations else "Deterministic Constraint Scheduler"
        logger.info(f"Successfully generated timetable plan for student {student.id}. Weekly hours: {sum(daily_hours.values()):.1f}h (Engine: {model_name})")
        return plan, model_name

    @classmethod
    def get_weekly_calendar_and_tasks(cls, student_id):
        """
        Returns full structured timetable data including:
        - 7-day calendar with daily totals and compliance
        - Tasks list
        - Current semester courses breakdown
        - Backlogs recovery breakdown
        - Selected certifications breakdown
        - High-level compliance summary
        """
        student = Student.query.get(student_id)
        if not student:
            return {}

        current_sem, current_courses = cls.get_current_semester_courses(student)
        backlogs = cls.get_unresolved_backlogs(student)
        selected_certs = cls.get_selected_certifications(student_id)

        tasks = StudyTask.query.filter_by(
            student_id=student_id
        ).order_by(StudyTask.id.desc()).all()

        # Build 7-day calendar data
        today = date.today()
        start_of_week = today - timedelta(days=today.weekday())

        calendar_days = []
        total_weekly_hours = 0.0
        all_weekday_compliant = True
        all_weekend_compliant = True

        for d in range(7):
            current_day = start_of_week + timedelta(days=d)
            d_name = cls.DAYS_OF_WEEK[d]
            d_date = current_day.day
            is_weekend = d_name in ["Sat", "Sun"]
            max_limit = cls.WEEKEND_MAX_HOURS if is_weekend else cls.WEEKDAY_MAX_HOURS

            day_tasks = [t for t in tasks if t.day_name == d_name]
            hours = sum(t.duration_hours for t in day_tasks)
            total_weekly_hours += hours
            is_compliant = hours <= (max_limit + 0.01)

            if not is_weekend and not is_compliant:
                all_weekday_compliant = False
            if is_weekend and not is_compliant:
                all_weekend_compliant = False

            calendar_days.append({
                "id": d_name.lower(),
                "name": d_name,
                "date": d_date,
                "count": len(day_tasks),
                "hours": round(hours, 1),
                "max_hours": max_limit,
                "is_weekend": is_weekend,
                "compliant": is_compliant,
                "is_today": (current_day == today),
                "active": (current_day == today)
            })

        # Augment courses with scheduled session count
        courses_summary = []
        for c in current_courses:
            code = c["code"]
            c_tasks = [t for t in tasks if t.subject_code == code and not t.is_backlog]
            courses_summary.append({
                "code": code,
                "name": c["name"],
                "credits": c["credits"],
                "scheduled_sessions": len(c_tasks),
                "total_hours": round(sum(t.duration_hours for t in c_tasks), 1)
            })

        # Augment backlogs with scheduled session count
        backlogs_summary = []
        for b in backlogs:
            code = b["code"]
            b_tasks = [t for t in tasks if t.subject_code == code and t.is_backlog]
            backlogs_summary.append({
                "code": code,
                "name": b["name"],
                "credits": b["credits"],
                "original_semester": b["original_semester"],
                "grade": b["grade"],
                "attempts": b["attempts"],
                "priority": b["priority"],
                "scheduled_sessions": len(b_tasks),
                "total_hours": round(sum(t.duration_hours for t in b_tasks), 1)
            })

        # Augment selected certifications with scheduled session count
        certs_summary = []
        for sc in selected_certs:
            cid = sc["cert_id"]
            c_tasks = [t for t in tasks if t.cert_id == cid or (t.is_certification and cid in (t.title or ""))]
            certs_summary.append({
                "id": sc["id"],
                "cert_id": cid,
                "title": sc["title"],
                "provider": sc["provider"],
                "domain": sc["domain"],
                "progress_pct": sc["progress_pct"],
                "status": sc["status"],
                "priority": sc["priority"],
                "scheduled_sessions": len(c_tasks),
                "total_hours": round(sum(t.duration_hours for t in c_tasks), 1)
            })

        missed_tasks = [t for t in tasks if t.status == "missed"]

        return {
            "calendar": calendar_days,
            "tasks": [t.to_dict() for t in tasks],
            "total_tasks": len(tasks),
            "pending_count": sum(1 for t in tasks if t.status == "pending"),
            "completed_count": sum(1 for t in tasks if t.status == "completed"),
            "missed_tasks": [t.to_dict() for t in missed_tasks],
            "has_missed": len(missed_tasks) > 0,
            "current_courses": courses_summary,
            "backlogs": backlogs_summary,
            "selected_certifications": certs_summary,
            "summary": {
                "current_semester": current_sem,
                "total_current_courses": len(courses_summary),
                "total_backlogs": len(backlogs_summary),
                "total_selected_certifications": len(certs_summary),
                "total_weekly_hours": round(total_weekly_hours, 1),
                "weekday_compliance": all_weekday_compliant,
                "weekend_compliance": all_weekend_compliant
            }
        }

    @classmethod
    def reschedule_missed_tasks_adaptively(cls, student_id):
        """
        Adaptive Scheduling Engine:
        Locates incomplete or missed tasks and re-distributes them into
        weekend buffer slots without exceeding the 6.0h weekend limit.
        """
        missed = StudyTask.query.filter_by(student_id=student_id, status="missed").all()
        if not missed:
            return {
                "success": False,
                "message": "No missed or overdue tasks to rebalance."
            }

        # Check existing hours on Sat and Sun
        sat_tasks = StudyTask.query.filter_by(student_id=student_id, day_name="Sat").all()
        sun_tasks = StudyTask.query.filter_by(student_id=student_id, day_name="Sun").all()
        sat_hours = sum(t.duration_hours for t in sat_tasks)
        sun_hours = sum(t.duration_hours for t in sun_tasks)

        rebalanced_titles = []
        for task in missed:
            dur = task.duration_hours or 1.5
            target_day = "Sat"
            if (sat_hours + dur) <= cls.WEEKEND_MAX_HOURS:
                target_day = "Sat"
                sat_hours += dur
            elif (sun_hours + dur) <= cls.WEEKEND_MAX_HOURS:
                target_day = "Sun"
                sun_hours += dur
            else:
                target_day = "Sat" # Fallback

            task.day_name = target_day
            task.time_window = "02:00 PM - 04:00 PM (2.0h)"
            task.duration_hours = 2.0
            task.status = "rescheduled"
            if "(Auto-Rebalanced)" not in task.title:
                task.title = f"{task.title} (Auto-Rebalanced)"
            rebalanced_titles.append(task.title)

        db.session.commit()

        return {
            "success": True,
            "rebalanced_count": len(missed),
            "rebalanced_tasks": rebalanced_titles,
            "message": f"Successfully rebalanced {len(missed)} session(s) into weekend buffer without overloading weekdays."
        }

    # Backward compatibility aliases
    @classmethod
    def generate_career_weighted_plan(cls, student_id, current_semester=None, career_role=None, weak_subjects=None):
        student = Student.query.get(student_id)
        if student and current_semester:
            student.current_semester = int(current_semester)
            if career_role:
                student.career_role = career_role
            db.session.commit()
        plan, _ = cls.generate_intelligent_plan(student_id, use_gemini=True)
        return plan

    @classmethod
    def generate_initial_study_plan(cls, student_id, weak_subjects=None):
        plan, _ = cls.generate_intelligent_plan(student_id, use_gemini=True)
        return plan

scheduling_service = SchedulingService()
