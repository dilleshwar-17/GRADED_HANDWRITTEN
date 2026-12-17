from fastapi.testclient import TestClient
from app.main import app
from app.db import init_db, SessionLocal
from app.models import Examination, Submission, GradingRun
import json

init_db()
db = SessionLocal()

# Check run 671 (Tesseract) metadata
run = db.query(GradingRun).filter(GradingRun.id == 671).first()
print(f'Run 671:')
print(f'  Transcription: {run.transcription[:300]}...')
print(f'  Confidence: {run.confidence_score}')
print(f'  Marks: {run.marks}')
print(f'  Explanation: {run.explanation}')
print()

# Check grading metadata for run
from app.orchestrator.job_manager import JobManager
job_manager = JobManager(db)
job = job_manager.get_job('submission_256')
if job:
    print('Job metadata grading keys:')
    for k in sorted(job.metadata.keys()):
        if 'grading_A' in k or 'grading_B' in k:
            v = job.metadata[k]
            print(f'  {k}: marks={v.get("marks")}, explanation={v.get("explanation", "")[:100]}')
else:
    print('No job found')

db.close()