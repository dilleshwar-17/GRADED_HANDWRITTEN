#!/usr/bin/env python
"""End-to-end submission in-process (no background server needed).

Uploads a real student page through the normal API and shows every run.
"""

import os

from fastapi.testclient import TestClient

from app.main import app
from app.db import init_db, SessionLocal
from app.models import Submission, GradingRun

PAGE = os.path.join("evaluation", "vision_test_page.png")
EXAM_ID = 124

init_db()
client = TestClient(app)
db = SessionLocal()

with open(PAGE, "rb") as f:
    resp = client.post(
        "/api/submissions",
        params={"force_reprocess": "true"},
        data={"examination_id": EXAM_ID, "student_id": "Student_1"},
        files={"file": ("page_0002.png", f, "image/png")},
    )

print(f"HTTP {resp.status_code}")
sub = resp.json()
print(f"submission id: {sub['id']}  published: {sub['is_published']}")

runs = db.query(GradingRun).filter(GradingRun.submission_id == sub["id"]).order_by(GradingRun.run_number).all()
print()
print("Runs (actual outcomes):")
for run in runs:
    print(f"  run {run.run_number} {run.approach}")
    print(f"    status={run.status} marks={run.marks} conf={run.confidence_score} "
          f"time={run.processing_time_ms}ms")
    if run.error_message:
        print(f"    error={run.error_message[:120]}")
    if run.transcription:
        print(f"    transcription[:80]={run.transcription[:80]!r}")

db.close()
