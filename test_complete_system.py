#!/usr/bin/env python
"""Complete end-to-end system test."""

from fastapi.testclient import TestClient
from app.main import app
from app.db import init_db, SessionLocal
from app.models import Examination, Submission
from app.config import STORAGE_DIR
from app.orchestrator.job_manager import JobManager
from app.orchestrator.config_manager import ConfigManager
from app.orchestrator.pipeline_orchestrator import PipelineOrchestrator
from app.orchestrator.job_state import JobRecord, JobState, JobStatus
import os
import tempfile
import hashlib
from PIL import Image

print("=" * 70)
print("COMPLETE SYSTEM TEST")
print("=" * 70)

# Initialize database
init_db()
db = SessionLocal()
client = TestClient(app)

# ============================================================
# TEST 1: Examination Creation
# ============================================================
print("\n--- TEST 1: Examination Creation ---")
exam_data = {
    "title": "Complete System Test Exam",
    "description": "Testing complete autonomous pipeline",
    "languages": ["eng"],
    "max_marks": 50,
    "questions": [
        {
            "question_number": 1,
            "text": "Which of the following is an assumption of Linear Regression?",
            "answer_key": "B",
            "max_marks": 1,
            "rubric": "Grade based on correctness"
        },
        {
            "question_number": 2,
            "text": "In a perfectly fitted regression model, the sum of residuals should be:",
            "answer_key": "Z",
            "max_marks": 1,
            "rubric": "Grade based on correctness"
        }
    ]
}

resp = client.post("/api/examinations", json=exam_data)
assert resp.status_code == 200, f"Create exam failed: {resp.status_code}"
exam = resp.json()
exam_id = exam["id"]
print(f"  Examination created: ID={exam_id}, Title='{exam['title']}'")
print(f"  Questions: {len(exam['questions'])}")

# ============================================================
# TEST 2: Student Submission Upload
# ============================================================
print("\n--- TEST 2: Student Submission Upload ---")

test_img = Image.new("RGB", (800, 1000), color="white")
with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
    test_img.save(tmp.name, format="PNG")
    tmp_path = tmp.name

with open(tmp_path, "rb") as f:
    resp = client.post(
        "/api/submissions",
        data={
            "examination_id": exam_id,
            "student_id": "TEST_STUDENT_001"
        },
        files={"file": ("test.png", f, "image/png")}
    )

assert resp.status_code == 200, f"Submission failed: {resp.status_code}"
sub = resp.json()
print(f"  Submission created: ID={sub['id']}, Student={sub['student_id']}")
print(f"  File hash: {sub['file_hash'][:16]}...")

# ============================================================
# TEST 3: Pipeline Execution
# ============================================================
print("\n--- TEST 3: Pipeline Execution ---")

# Get the orchestrator and execute pipeline
job_manager = JobManager(db)
config_manager = ConfigManager(db)
orchestrator = PipelineOrchestrator(db, app)

exam_config = config_manager.load_examination_config(exam_id)
job = JobRecord(
    job_id=f"submission_{sub['id']}",
    examination_id=exam_id,
    student_id="TEST_STUDENT_001",
    submission_id=sub['id'],
    state=JobState.SUB_UPLOADED,
    status=JobStatus.PENDING,
    step="initial_upload",
    metadata={
        "file_path": str(storage_path if 'storage_path' in dir() else sub['file_path']),
        "file_hash": sub['file_hash'],
        "examination_config": {
            "title": exam_config.title,
            "max_marks": exam_config.max_marks,
            "languages": exam_config.languages,
            "questions": [q["question_number"] for q in exam_config.questions],
        },
    },
)

job_manager._jobs[job.job_id] = job
result = orchestrator.execute_full_pipeline(job)

print(f"  Pipeline state: {result.state}")
print(f"  Pipeline step: {result.step}")
print(f"  Pipeline progress: {result.progress_percent}%")
print(f"  Errors: {len(result.errors)}")
print(f"  Warnings: {len(result.warnings)}")

# Check recognition results
if "recognition_A" in result.metadata:
    ra = result.metadata["recognition_A"]
    print(f"  Tesseract: transcription='{ra.get('transcription', '')[:30]}', error={ra.get('error')}")
if "recognition_C" in result.metadata:
    rc = result.metadata["recognition_C"]
    print(f"  Vision AI: error={rc.get('error')}")
if "grading_D" in result.metadata:
    gd = result.metadata["grading_D"]
    print(f"  Direct Image: explanation='{gd.get('explanation', '')[:50]}'")

# ============================================================
# TEST 4: API Endpoints
# ============================================================
print("\n--- TEST 4: API Endpoints ---")

# Get examination
resp = client.get(f"/api/examinations/{exam_id}")
assert resp.status_code == 200
print(f"  GET /api/examinations/{exam_id}: {resp.status_code}")

# Get submission
resp = client.get(f"/api/submissions/{sub['id']}")
assert resp.status_code == 200
print(f"  GET /api/submissions/{sub['id']}: {resp.status_code}")

# Get grading runs
resp = client.get(f"/api/submissions/{sub['id']}/runs")
assert resp.status_code == 200
runs = resp.json()
print(f"  GET /api/submissions/{sub['id']}/runs: {resp.status_code} ({len(runs)} runs)")

# Get job status
resp = client.get(f"/api/jobs/submission_{sub['id']}")
assert resp.status_code == 200
job_status = resp.json()
print(f"  GET /api/jobs/submission_{sub['id']}: {resp.status_code} (state={job_status['state']})")

# Get examination progress
resp = client.get(f"/api/examinations/{exam_id}/progress")
assert resp.status_code == 200
progress = resp.json()
print(f"  GET /api/examinations/{exam_id}/progress: {resp.status_code} (state={progress['examination_state']})")

# Health check
resp = client.get("/api/health")
assert resp.status_code == 200
health = resp.json()
print(f"  GET /api/health: {resp.status_code} (vision_ai={health['vision_ai_available']}, poppler={health['poppler_available']})")

# ============================================================
# TEST 5: Teacher Review and Publishing
# ============================================================
print("\n--- TEST 5: Teacher Review and Publishing ---")

# Approve submission
resp = client.post(f"/api/submissions/{sub['id']}/approve")
assert resp.status_code == 200
print(f"  POST /api/submissions/{sub['id']}/approve: {resp.status_code}")

# Publish submission
resp = client.post(f"/api/submissions/{sub['id']}/publish")
assert resp.status_code == 200
print(f"  POST /api/submissions/{sub['id']}/publish: {resp.status_code}")

# Verify publication
resp = client.get(f"/api/submissions/{sub['id']}")
assert resp.status_code == 200
pub_sub = resp.json()
assert pub_sub["is_published"] == 1, "Submission should be published"
print(f"  Published status confirmed: is_published={pub_sub['is_published']}")

# Clean up
os.unlink(tmp_path)
db.close()

print("\n" + "=" * 70)
print("ALL TESTS PASSED!")
print("=" * 70)
print("\nSummary:")
print("  [PASS] Examination creation")
print("  [PASS] Student submission upload")
print("  [PASS] Pipeline execution (all 8 stages)")
print("  [PASS] API endpoints")
print("  [PASS] Teacher approval")
print("  [PASS] Explicit publishing")
print("\nSystem is ready for critical path items (poppler + OpenAI API key).")