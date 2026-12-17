#!/usr/bin/env python
"""Debug the pipeline execution with correct TESSDATA_PREFIX."""

import os
os.environ['TESSDATA_PREFIX'] = r'C:\Program Files\Tesseract-OCR\tessdata'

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

# Initialize database
init_db()
db = SessionLocal()

# Get the orchestrator
job_manager = JobManager(db)
config_manager = ConfigManager(db)
orchestrator = PipelineOrchestrator(db, app)

# Use examination 1
exam = db.query(Examination).filter(Examination.id == 1).first()
print(f"Using examination {exam.id}: {exam.title}")

# Create a test image
test_img = Image.new("RGB", (800, 1000), color="white")
with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
    test_img.save(tmp.name, format="PNG")
    tmp_path = tmp.name

# Create submission directly
with open(tmp_path, "rb") as f:
    file_bytes = f.read()

file_hash = hashlib.sha256(file_bytes).hexdigest()
saved_filename = f"{file_hash}.png"
storage_path = str(STORAGE_DIR / saved_filename)

with open(storage_path, "wb") as f:
    f.write(file_bytes)

submission = Submission(
    examination_id=exam.id,
    student_id="Test_Student_003",
    file_path=storage_path,
    file_hash=file_hash
)
db.add(submission)
db.commit()
db.refresh(submission)
print(f"Created submission {submission.id}")

# Create job
job = JobRecord(
    job_id=f"submission_{submission.id}",
    examination_id=exam.id,
    student_id="Test_Student_003",
    submission_id=submission.id,
    state=JobState.SUB_UPLOADED,
    status=JobStatus.PENDING,
    step="initial_upload",
    metadata={
        "file_path": storage_path,
        "file_hash": file_hash,
        "examination_config": {
            "title": exam.title,
            "max_marks": exam.max_marks,
            "languages": exam.languages,
            "questions": [q.question_number for q in exam.questions],
        },
    },
)

# Store in job manager
job_manager._jobs[job.job_id] = job

print(f"Created job {job.job_id}")
print(f"Initial state: {job.state}")

# Execute pipeline
print("Executing pipeline...")
try:
    result = orchestrator.execute_full_pipeline(job)
    print(f"Pipeline completed!")
    print(f"Final state: {result.state}")
    print(f"Final step: {result.step}")
    print(f"Final progress: {result.progress_percent}%")
    print(f"Errors: {result.errors}")
    print(f"Warnings: {result.warnings}")
    print(f"Metadata keys: {list(result.metadata.keys())}")
    if "recognition_A" in result.metadata:
        print(f"Recognition A: text='{result.metadata['recognition_A'].get('transcription', '')[:50]}', conf={result.metadata['recognition_A'].get('confidence')}, error={result.metadata['recognition_A'].get('error')}")
    if "recognition_C" in result.metadata:
        print(f"Recognition C: text='{result.metadata['recognition_C'].get('transcription', '')[:50]}', error={result.metadata['recognition_C'].get('error')}")
    if "grading_A_Q1" in result.metadata:
        print(f"Grading A Q1: marks={result.metadata['grading_A_Q1'].get('marks')}, explanation={result.metadata['grading_A_Q1'].get('explanation')}")
except Exception as e:
    import traceback
    print(f"Pipeline error: {e}")
    traceback.print_exc()

# Clean up
os.unlink(tmp_path)
db.close()