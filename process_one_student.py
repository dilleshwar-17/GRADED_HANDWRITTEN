#!/usr/bin/env python
"""Upload one real student PDF to examination #124 and show every run."""

import time

import httpx

BASE = "http://127.0.0.1:8765"
EXAM_ID = 124
STUDENT = "Student_20"   # 2-page PDF
PDF = rf"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten\data\dataset\Student_Pdf\{STUDENT}.pdf"

print(f"Uploading {STUDENT} ...", flush=True)
start = time.time()
with open(PDF, "rb") as f:
    resp = httpx.post(
        f"{BASE}/api/submissions",
        data={"examination_id": str(EXAM_ID), "student_id": STUDENT},
        files={"file": (f"{STUDENT}.pdf", f, "application/pdf")},
        timeout=1800,
    )
elapsed = time.time() - start
print(f"HTTP {resp.status_code} in {elapsed:.0f}s")
sub = resp.json()
job = httpx.get(f"{BASE}/api/jobs/submission_{sub['id']}", timeout=60).json()
runs = httpx.get(f"{BASE}/api/submissions/{sub['id']}/runs", timeout=60).json()
print(f"submission id : {sub['id']}")
print(f"pipeline state: {job['state']} / {job['step']}")
print("runs:")
for r in runs:
    print(f"  run {r['run_number']} {r['approach']}: status={r['status']} marks={r['marks']} "
          f"conf={r['confidence_score']} time={r['processing_time_ms']}ms err={(r['error_message'] or '')[:80]}")
