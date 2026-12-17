import sys
sys.path.insert(0, r'C:\Users\srira\Downloads\graded_handwritten')
from app.db import SessionLocal, init_db
from app.orchestrator.job_manager import JobManager
import json

init_db()
db = SessionLocal()
job_manager = JobManager(db)
jobs = job_manager.get_all_jobs()
print(f'Found {len(jobs)} jobs:')
for job in jobs:
    print(f'  Job: {job.job_id}, exam={job.examination_id}, sub={job.submission_id}, state={job.state}, step={job.step}, progress={job.progress_percent}')
    if job.metadata:
        meta = job.metadata
        if 'recognition_A' in meta:
            ra = meta['recognition_A']
            print(f'    Recognition A: trans_len={len(ra.get("transcription", ""))}, conf={ra.get("confidence", 0)}, error={ra.get("error")}')
        if 'recognition_B' in meta:
            rb = meta['recognition_B']
            print(f'    Recognition B: trans_len={len(rb.get("transcription", ""))}, conf={rb.get("confidence", 0)}, error={rb.get("error")}')
        if 'recognition_C' in meta:
            rc = meta['recognition_C']
            print(f'    Recognition C: trans_len={len(rc.get("transcription", ""))}, conf={rc.get("confidence", 0)}, error={rc.get("error")}')
        if 'paths_complete' in meta:
            print(f'    Paths complete: {meta["paths_complete"]}')
        if 'engines_complete' in meta:
            print(f'    Engines complete: {meta["engines_complete"]}')
        if 'total_marks' in meta:
            print(f'    Total marks: {meta["total_marks"]}')
        if 'best_scores_per_question' in meta:
            print(f'    Best scores: {meta["best_scores_per_question"]}')
        if 'grading_D' in meta:
            gd = meta['grading_D']
            print(f'    Grading D: total_marks={gd.get("total_marks")}, error={gd.get("error")}')
        for k in meta:
            if k.startswith('grading_A_'):
                print(f'    {k}: {meta[k]}')
            if k.startswith('grading_B_'):
                print(f'    {k}: {meta[k]}')
            if k.startswith('grading_C_'):
                print(f'    {k}: {meta[k]}')
        if 'errors' in meta:
            print(f'    Errors: {meta["errors"]}')
db.close()