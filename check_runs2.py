from fastapi.testclient import TestClient
from app.main import app
from app.db import init_db, SessionLocal
from app.models import Examination, Submission, GradingRun
import os

init_db()
db = SessionLocal()

# Check all runs for exam 239
runs = db.query(GradingRun).join(Submission).filter(Submission.examination_id == 239).all()
for r in runs:
    sub = db.query(Submission).filter(Submission.id == r.submission_id).first()
    exam = db.query(Examination).filter(Examination.id == sub.examination_id).first() if sub else None
    print(f'Run: {r.id}, exam={exam.id if exam else "N/A"}, sub={r.submission_id}, approach={r.approach}, status={r.status}, marks={r.marks}')
    if r.transcription:
        print(f'  Transcription: {r.transcription[:100]}...')
    if r.error_message:
        print(f'  Error: {r.error_message}')

db.close()