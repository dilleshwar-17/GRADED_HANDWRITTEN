#!/usr/bin/env python
"""Upload two real student PDFs to examination #124 through the normal API."""

import time

import httpx

BASE = "http://127.0.0.1:8765"
EXAM_ID = 124
DATA = r"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten\data\dataset\Student_Pdf"

STUDENTS = ["Student_16", "Student_18"]  # both 2-page PDFs (fastest real documents)

for student in STUDENTS:
    pdf_path = f"{DATA}\\{student}.pdf"
    print(f"\nUploading {student} ({pdf_path}) ...", flush=True)
    start = time.time()
    with open(pdf_path, "rb") as f:
        resp = httpx.post(
            f"{BASE}/api/submissions",
            data={"examination_id": str(EXAM_ID), "student_id": student},
            files={"file": (f"{student}.pdf", f, "application/pdf")},
            timeout=1800,
        )
    elapsed = time.time() - start
    print(f"  HTTP {resp.status_code} in {elapsed:.0f}s", flush=True)
    if resp.status_code == 200:
        sub = resp.json()
        job = httpx.get(f"{BASE}/api/jobs/submission_{sub['id']}", timeout=60).json()
        runs = httpx.get(f"{BASE}/api/submissions/{sub['id']}/runs", timeout=60).json()
        print(f"  submission id : {sub['id']}")
        print(f"  pipeline state: {job['state']} / {job['step']}")
        for r in runs:
            print(f"    run {r['run_number']} {r['approach']}: status={r['status']} "
                  f"marks={r['marks']} err={(r['error_message'] or '')[:60]}")
    else:
        print(f"  body: {resp.text[:200]}")

print("\nDone.")
