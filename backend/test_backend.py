import os
import sys
import json
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.app import app
from backend.database.db import db
from backend.models import Student, SemesterRecord, SubjectRecord, StudyTask

def run_tests():
    print("==========================================")
    print("GradeWise AI: Backend Verification Tests")
    print("==========================================")
    
    client = app.test_client()

    # 1. Health Check
    res = client.get("/api/health")
    assert res.status_code == 200, f"Health check failed: {res.status_code}"
    health_data = res.get_json()
    print("1. Health Check -> PASSED:", health_data["status"], "| Gemini Configured:", health_data["gemini_configured"])

    # 2. Clean Academic Profile (Empty State)
    res = client.get("/api/academic/profile")
    assert res.status_code == 200
    profile_data = res.get_json()["data"]
    print("2. Academic Profile -> PASSED | Student:", profile_data["student"]["name"], "| Current CGPA:", profile_data["current_cgpa"])

    # 3. Test Sync Semester 1 Marks
    sample_sem1_subjects = [
        {"code": "MTH165", "name": "Mathematics for Engineers", "credits": 4.0, "components": {"att": 4, "ca": 19, "mid": 15, "objend": 15, "thend": 16}, "attendance_percentage": 85.0},
        {"code": "INT108", "name": "Python Programming", "credits": 4.0, "components": {"att": 5, "ca": 34, "end": 38}, "attendance_percentage": 92.0},
        {"code": "CSE111", "name": "Orientation to Computing-I", "credits": 2.0, "components": {"att": 20, "ca": 43, "end": 24}, "attendance_percentage": 95.0},
        {"code": "CSE326", "name": "Internet Programming Laboratory", "credits": 2.0, "components": {"att": 5, "ca": 42, "end": 35}, "attendance_percentage": 90.0},
        {"code": "ECE249", "name": "Basic Electrical and Electronics Engg", "credits": 3.0, "components": {"att": 3, "ca": 17, "mid": 12, "objend": 5, "thend": 9}, "attendance_percentage": 76.0},
        {"code": "CHE110", "name": "Environmental Studies", "credits": 2.0, "components": {"att": 3, "ca": 26, "mid": 16, "end": 27}, "attendance_percentage": 82.0},
        {"code": "ECE279", "name": "Basic Electrical & Electronics Lab", "credits": 1.0, "components": {"att": 2, "ca": 24, "end": 37}, "attendance_percentage": 74.0}
    ]
    res = client.post("/api/academic/semesters/1/sync", json={"track_or_cycle": "ece", "subjects": sample_sem1_subjects})
    assert res.status_code == 200, f"Sync failed: {res.get_json()}"
    sync_data = res.get_json()
    print("3. Sync Semester 1 Marks -> PASSED | Recorded SGPA:", sync_data["data"]["sgpa"], "| New CGPA:", sync_data["current_cgpa"])

    # 4. ML SGPA Prediction
    res = client.get("/api/prediction/sgpa?credits=24")
    assert res.status_code == 200
    pred_data = res.get_json()["prediction_data"]
    print("4. ML SGPA Prediction -> PASSED | Has Prediction:", pred_data["has_prediction"], "| Forecast SGPA:", pred_data.get("predicted_sgpa"), "| Confidence:", pred_data.get("confidence"))

    # 5. K-Means Subject Performance Clustering
    res = client.get("/api/analytics/subject-clusters")
    assert res.status_code == 200
    cluster_data = res.get_json()["clustering_data"]
    print("5. K-Means Subject Clusters -> PASSED | Analyzed Subjects:", cluster_data["summary"]["total_analyzed"], "| Breakdown:", cluster_data["summary"])

    # 6. Dynamic Academic Insights
    res = client.get("/api/analytics/insights")
    assert res.status_code == 200
    insights_data = res.get_json()
    print("6. Dynamic Insights -> PASSED | Insights Generated:", insights_data["count"])
    for ins in insights_data["insights"][:2]:
        print(f"   - [{ins['type'].upper()}] {ins['title']}: {ins['text'][:80]}...")

    # 7. Study Planner Generation & Adaptive Rescheduling
    res = client.post("/api/planner/generate", json={"weak_subjects": [{"code": "ECE249"}]})
    assert res.status_code == 200
    plan_data = res.get_json()["data"]
    print("7. Study Planner Generation -> PASSED | Total Tasks Scheduled:", plan_data["total_tasks"])

    # Test adding a custom task
    res = client.post("/api/planner/tasks", json={
        "title": "MTH165: Matrix Eigenvalues & Vector Space Revision",
        "subject_code": "MTH165",
        "day": "Fri",
        "time": "05:30 PM - 07:00 PM",
        "priority": "high",
        "duration_hours": 1.5
    })
    assert res.status_code == 200
    new_task = res.get_json()["task"]
    print("8. Add Custom Task -> PASSED | Task ID:", new_task["id"], "| Title:", new_task["title"])

    # Test marking task completed
    res = client.patch(f"/api/planner/tasks/{new_task['id']}", json={"completed": True})
    assert res.status_code == 200
    updated_task = res.get_json()["task"]
    assert updated_task["completed"] == True
    print("9. Complete Task -> PASSED | Status:", updated_task["status"])

    # Test marking a task as missed and rebalancing adaptively
    with app.app_context():
        missed_task = StudyTask.query.filter_by(status="pending").first()
        if missed_task:
            missed_task.status = "missed"
            db.session.commit()
            print("   Marked task as missed:", missed_task.title)

    res = client.post("/api/planner/reschedule")
    assert res.status_code == 200
    resched_data = res.get_json()
    print("10. Adaptive Rescheduling -> PASSED | Result:", resched_data["message"])

    print("\n==========================================")
    print("ALL 10 BACKEND UNIT TESTS PASSED!")
    print("==========================================")

if __name__ == "__main__":
    run_tests()

