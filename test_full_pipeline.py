#!/usr/bin/env python
"""Test the full pipeline end-to-end."""

from fastapi.testclient import TestClient
from app.main import app
from app.db import init_db, SessionLocal
from app.models import Examination
import os
import tempfile
from PIL import Image

# Initialize database
init_db()
db = SessionLocal()

# Check existing examinations
exams = db.query(Examination).all()
print(f"Examinations in DB: {len(exams)}")
for e in exams:
    print(f"  Exam {e.id}: {e.title} ({len(e.questions)} questions)")

# Use the first examination
exam = exams[0]
print(f"\nUsing examination {exam.id}: {exam.title}")

# Create a test image
test_img = Image.new("RGB", (800, 1000), color="white")
with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
    test_img.save(tmp.name, format="PNG")
    tmp_path = tmp.name

# Upload the image
client = TestClient(app)
with open(tmp_path, "rb") as f:
    resp = client.post(
        "/api/submissions",
        data={
            "examination_id": exam.id,
            "student_id": "Test_Student_001"
        },
        files={"file": ("test.png", f, "image/png")}
    )

print(f"\nSubmit response: {resp.status_code}")
if resp.status_code == 200:
    sub = resp.json()
    print(f"Submission ID: {sub['id']}")
    print(f"Student ID: {sub['student_id']}")
    print(f"Is published: {sub['is_published']}")
    
    # Check grading runs
    resp2 = client.get(f"/api/submissions/{sub['id']}/runs")
    if resp2.status_code == 200:
        runs = resp2.json()
        print(f"Grading runs: {len(runs)}")
        for run in runs:
            print(f"  Run {run['run_number']}: {run['approach']} - {run['status']} - marks: {run['marks']} - error: {run['error_message']}")
    
    # Check job status
    resp3 = client.get(f"/api/jobs/submission_{sub['id']}")
    if resp3.status_code == 200:
        job = resp3.json()
        print(f"Job state: {job['state']} - step: {job['step']} - progress: {job['progress_percent']}%")
        if job.get('errors'):
            print(f"Errors: {job['errors']}")

# Clean up
os.unlink(tmp_path)
db.close()
print("\nPipeline test complete!")