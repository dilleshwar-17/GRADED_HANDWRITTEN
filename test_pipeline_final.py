#!/usr/bin/env python
"""Full pipeline test with fresh imports."""

import os
os.environ['TESSDATA_PREFIX'] = r'C:\Program Files\Tesseract-OCR\tessdata'

# Clear cached imports
import sys
for mod in list(sys.modules.keys()):
    if any(x in mod for x in ['app.', 'engines.', 'services.']):
        del sys.modules[mod]

from fastapi.testclient import TestClient
from app.main import app
from app.db import init_db, SessionLocal
from app.models import Examination, Submission
from app.config import STORAGE_DIR, DEFAULT_OCR_LANGUAGES
from app.orchestrator.job_manager import JobManager
from app.orchestrator.config_manager import ConfigManager
from app.orchestrator.pipeline_orchestrator import PipelineOrchestrator
from app.orchestrator.job_state import JobRecord, JobState, JobStatus
import tempfile
import hashlib
from PIL import Image

print(f"DEFAULT_OCR_LANGUAGES: {DEFAULT_OCR_LANGUAGES}")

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
print(f"Questions: {[(q.question_number, q.answer_key, q.max_marks) for q in exam.questions]}")

# Create a test image with some text-like content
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
    student_id="Test_Student_Final",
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
    student_id="Test_Student_Final",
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
result = orchestrator.execute_full_pipeline(job)
print(f"Pipeline completed!")
print(f"Final state: {result.state}")
print(f"Final step: {result.step}")
print(f"Final progress: {result.progress_percent}%")
print(f"Errors: {result.errors}")
print(f"Warnings: {result.warnings}")

# Show recognition results
if "recognition_A" in result.metadata:
    ra = result.metadata["recognition_A"]
    print(f"\nRecognition A (Tesseract):")
    print(f"  Transcription: {ra.get('transcription', '')[:100]!r}")
    print(f"  Confidence: {ra.get('confidence')}")
    print(f"  Error: {ra.get('error')}")

if "recognition_C" in result.metadata:
    rc = result.metadata["recognition_C"]
    print(f"\nRecognition C (Vision AI):")
    print(f"  Transcription: {rc.get('transcription', '')[:50]!r}")
    print(f"  Error: {rc.get('error')}")

# Show grading results
for key in result.metadata:
    if key.startswith("grading_A_Q"):
        print(f"\nGrading A {key}: marks={result.metadata[key].get('marks')}, explanation={result.metadata[key].get('explanation')[:50]!r}")

if "grading_D" in result.metadata:
    gd = result.metadata["grading_D"]
    print(f"\nGrading D (Direct Image):")
    print(f"  Explanation: {gd.get('explanation', '')[:100]!r}")
    print(f"  Error: {gd.get('error')}")

# Clean up
os.unlink(tmp_path)
db.close()
print("\nPipeline test complete!")