import sys
sys.path.insert(0, r'C:\Users\srira\Downloads\graded_handwritten')
from app.db import SessionLocal
from app.models import Job, GradingRun
import json

db = SessionLocal()
jobs = db.query(Job).all()
for job in jobs:
    print(f'Job ID: {job.id}, Exam: {job.examination_id}, Student: {job.student_id}, State: {job.state}, Step: {job.step}, Progress: {job.progress_percent}')
    if job.meta_json:
        meta = json.loads(job.meta_json)
        if 'recognition_A' in meta:
            ra = meta['recognition_A']
            print(f'  Recognition A: trans_len={len(ra.get("transcription", ""))}, conf={ra.get("confidence", 0)}, error={ra.get("error")}')
        if 'recognition_B' in meta:
            rb = meta['recognition_B']
            print(f'  Recognition B: trans_len={len(rb.get("transcription", ""))}, conf={rb.get("confidence", 0)}, error={rb.get("error")}')
        if 'recognition_C' in meta:
            rc = meta['recognition_C']
            print(f'  Recognition C: trans_len={len(rc.get("transcription", ""))}, conf={rc.get("confidence", 0)}, error={rc.get("error")}')
        if 'paths_complete' in meta:
            print(f'  Paths complete: {meta["paths_complete"]}')
        if 'engines_complete' in meta:
            print(f'  Engines complete: {meta["engines_complete"]}')
        if 'total_marks' in meta:
            print(f'  Total marks: {meta["total_marks"]}')
        if 'best_scores_per_question' in meta:
            print(f'  Best scores: {meta["best_scores_per_question"]}')
        if 'grading_D' in meta:
            gd = meta['grading_D']
            print(f'  Grading D: total_marks={gd.get("total_marks")}, error={gd.get("error")}')
        for k in meta:
            if k.startswith('grading_A_'):
                print(f'  {k}: {meta[k]}')
            if k.startswith('grading_B_'):
                print(f'  {k}: {meta[k]}')
            if k.startswith('grading_C_'):
                print(f'  {k}: {meta[k]}')
runs = db.query(GradingRun).all()
for run in runs:
    print(f'Run: Exam={run.examination_id}, Student={run.student_id}, Approach={run.approach}, Status={run.status}, Marks={run.marks}, Error={run.error_message}')
db.close()