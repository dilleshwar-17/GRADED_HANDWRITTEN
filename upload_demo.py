#!/usr/bin/env python
"""Upload a real student page image to the live server and print the outcome."""

import httpx
import os

BASE = "http://127.0.0.1:8765"
EXAM_ID = 79

# A real rendered student page (contains handwriting)
page = None
root = os.path.join("evaluation", "rendered_pages")
for d in sorted(os.listdir(root)):
    dpath = os.path.join(root, d)
    if os.path.isdir(dpath):
        pngs = sorted(f for f in os.listdir(dpath) if f.endswith(".png"))
        if pngs:
            page = os.path.join(dpath, pngs[1])  # page 2 - the answer page
            break

print(f"Uploading real student page: {page}")
print(f"  size: {os.path.getsize(page)} bytes")

with open(page, "rb") as f:
    resp = httpx.post(
        f"{BASE}/api/submissions",
        data={"examination_id": str(EXAM_ID), "student_id": "Student_1"},
        files={"file": (os.path.basename(page), f, "image/png")},
        timeout=600,
    )

print(f"HTTP {resp.status_code}")
sub = resp.json()
print(f"Submission ID: {sub['id']}")
print(f"  student_id : {sub['student_id']}")
print(f"  file_hash  : {sub['file_hash'][:24]}...")
print(f"  published  : {sub['is_published']} (never automatic)")
print(f"  final_marks: {sub['final_marks']}")

# Job status
job = httpx.get(f"{BASE}/api/jobs/submission_{sub['id']}", timeout=30).json()
print()
print(f"Job status:")
print(f"  state   : {job['state']}")
print(f"  step    : {job['step']}")
print(f"  progress: {job['progress_percent']}%")
print(f"  errors  : {len(job['errors'])}")
for e in job['errors']:
    print(f"    - {e['code']}: {e['message'][:100]}")

# Persisted grading runs
runs = httpx.get(f"{BASE}/api/submissions/{sub['id']}/runs", timeout=30).json()
print()
print(f"Persisted grading runs: {len(runs)}")
for r in runs:
    print(f"  run {r['run_number']} {r['approach']}: status={r['status']} marks={r['marks']} "
          f"error={ (r['error_message'] or '')[:70] }")
