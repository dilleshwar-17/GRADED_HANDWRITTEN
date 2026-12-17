#!/usr/bin/env python
"""End-to-end: submit a real student page through the live API and show
every approach's actual outcome (A OCR, B document model, C Vision,
D direct-image Vision)."""

import time

import httpx

BASE = "http://127.0.0.1:8765"
EXAM_ID = 124  # created earlier from the user's Question.pdf + answerkey.txt
PAGE = r"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten\evaluation\vision_test_page.png"

time.sleep(8)  # let the server boot

print(f"Uploading real student page to examination #{EXAM_ID} (forced reprocess) ...", flush=True)
start = time.time()
with open(PAGE, "rb") as f:
    resp = httpx.post(
        f"{BASE}/api/submissions",
        params={"force_reprocess": "true"},
        data={"examination_id": str(EXAM_ID), "student_id": "Student_1"},
        files={"file": ("page_0002.png", f, "image/png")},
        timeout=3600,
    )
print(f"HTTP {resp.status_code} in {time.time() - start:.0f}s")
sub = resp.json()
print(f"submission id: {sub['id']}  published: {sub['is_published']}")

job = httpx.get(f"{BASE}/api/jobs/submission_{sub['id']}", timeout=60)
if job.status_code == 200:
    job = job.json()
    print(f"pipeline state: {job['state']} / {job['step']}")
else:
    print(f"pipeline state: unavailable ({job.status_code})")
print()
print("Runs (actual outcomes):")
for run in httpx.get(f"{BASE}/api/submissions/{sub['id']}/runs", timeout=60).json():
    error = (run.get("error_message") or "")[:100]
    print(f"  run {run['run_number']} {run['approach']}")
    print(f"    status={run['status']} marks={run['marks']} "
          f"conf={run['confidence_score']} time={run['processing_time_ms']}ms")
    if error:
        print(f"    error={error}")
