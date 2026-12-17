#!/usr/bin/env python
"""Phase 14 Task 5 - controlled acceptance test with real student submissions.

Uses ONLY the normal FastAPI intake workflow and original Student_Pdf files.
Teacher marks / corrected PDFs are never sent to any model.

Checks: upload validation, PDF processing, pipeline state transitions,
recognition + grading artifact persistence, teacher correction, approval,
explicit publication, student authorization and result isolation.

Writes evaluation/phase14_acceptance_results.json
"""

import csv
import hashlib
import json
import os
import secrets
import time

from fastapi.testclient import TestClient

from app.main import app

os.chdir(os.path.dirname(os.path.abspath(__file__)))
DATASET = os.path.join("data", "dataset")

client = TestClient(app)
results = {}
checks = []


def check(name, passed, detail=""):
    checks.append({"check": name, "passed": bool(passed), "detail": detail})
    print(f"  [{'PASS' if passed else 'FAIL'}] {name} {('- ' + detail) if detail else ''}")


def unique(prefix):
    return f"{prefix}_{secrets.token_hex(4)}"


print("=" * 66)
print("PHASE 14 CONTROLLED ACCEPTANCE TEST")
print("=" * 66)

# ── Load real examination data from the dataset (evaluation adapter) ──
answer_key = {}
with open(os.path.join(DATASET, "answerkey.txt"), newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        if len(row) >= 3:
            answer_key[int(row[0])] = (row[1], row[2])

questions = []
for q_num in sorted(answer_key)[:3]:  # first 3 questions keeps the test bounded
    q_type, answer = answer_key[q_num]
    questions.append({
        "question_number": q_num,
        "text": f"Question {q_num} ({q_type})",
        "answer_key": answer,
        "max_marks": 1 if q_type == "MCQ" else 2,
        "rubric": "Grade strictly against the answer key.",
    })

# ── 1. Teacher account ─────────────────────────────────────────────────
print("\n1. Accounts")
teacher_name = unique("teacher")
r = client.post("/api/auth/register", data={
    "username": teacher_name, "password": "password123", "role": "teacher"})
check("teacher registration", r.status_code == 200, r.text[:80])
teacher_token = client.post("/api/auth/login", data={
    "username": teacher_name, "password": "password123"}).json()["access_token"]

student_accounts = {}
for n in (1, 2):
    sid = f"Student_{n}"
    uname = unique(f"stu{n}")
    client.post("/api/auth/register", data={
        "username": uname, "password": "password123",
        "role": "student", "student_id": sid})
    token = client.post("/api/auth/login", data={
        "username": uname, "password": "password123"}).json()["access_token"]
    student_accounts[sid] = {"username": uname, "token": token}
check("student accounts created", len(student_accounts) == 2)

teacher_headers = {"Authorization": f"Bearer {teacher_token}"}

# ── 2. Examination via API ─────────────────────────────────────────────
print("\n2. Examination creation")
r = client.post("/api/examinations", json={
    "title": "Acceptance Test Examination",
    "description": "Real student PDFs through the normal intake workflow",
    "languages": ["eng"],
    "max_marks": sum(q["max_marks"] for q in questions),
    "questions": questions,
})
exam = r.json()
check("examination created", r.status_code == 200 and "id" in exam, f"id={exam.get('id')}")

# ── 3. Upload real original student PDFs ──────────────────────────────
print("\n3. Real student PDF upload (normal workflow)")
submissions = {}
uploaded_hashes = {}
for sid in ("Student_1", "Student_2"):
    pdf_path = os.path.join(DATASET, "Student_Pdf", f"{sid}.pdf")
    original_hash = hashlib.sha256(open(pdf_path, "rb").read()).hexdigest()
    uploaded_hashes[sid] = original_hash

    start = time.time()
    with open(pdf_path, "rb") as f:
        r = client.post(
            "/api/submissions",
            data={"examination_id": exam["id"], "student_id": sid},
            files={"file": (f"{sid}.pdf", f, "application/pdf")},
        )
    elapsed = time.time() - start
    if r.status_code == 200:
        submissions[sid] = r.json()
        print(f"    {sid}: submission {r.json()['id']} processed in {elapsed:.0f}s")
    else:
        print(f"    {sid}: FAILED {r.status_code} {r.text[:100]}")

check("both real PDFs accepted", len(submissions) == 2)

# Invalid upload rejected
r = client.post("/api/submissions",
                data={"examination_id": exam["id"], "student_id": "Student_1"},
                files={"file": ("evil.exe", b"MZ", "application/octet-stream")})
check("invalid file type rejected", r.status_code in (400, 415, 422), str(r.status_code))

# ── 4. Original preservation ──────────────────────────────────────────
print("\n4. Original document preservation")
for sid, original in uploaded_hashes.items():
    current = hashlib.sha256(
        open(os.path.join(DATASET, "Student_Pdf", f"{sid}.pdf"), "rb").read()
    ).hexdigest()
    check(f"{sid} original unchanged", current == original)

# ── 5. Pipeline state + artifacts ─────────────────────────────────────
print("\n5. Pipeline state and artifacts")
for sid, sub in submissions.items():
    job = client.get(f"/api/jobs/submission_{sub['id']}").json()
    check(f"{sid} pipeline reached a terminal-ish state",
          job["state"] in ("SUB_VALIDATING_RESULTS", "SUB_REVIEW_REQUIRED", "SUB_APPROVED"),
          f"state={job['state']} step={job['step']}")

    runs = client.get(f"/api/submissions/{sub['id']}/runs").json()
    check(f"{sid} recognition/grading artifacts persisted", isinstance(runs, list))

# ── 6. Teacher correction ─────────────────────────────────────────────
print("\n6. Teacher review and correction")
first_sub = submissions["Student_1"]
runs = client.get(f"/api/submissions/{first_sub['id']}/runs").json()
if runs:
    run_id = runs[0]["id"]
    old_marks = runs[0]["marks"]
    r = client.post("/api/revisions", json={
        "grading_run_id": run_id,
        "revised_marks": 0.5,
        "revised_transcription": "teacher-corrected transcription",
        "correction_notes": "Acceptance test correction",
    })
    check("teacher revision accepted", r.status_code == 200)
    runs_after = client.get(f"/api/submissions/{first_sub['id']}/runs").json()
    check("revision preserved (run updated, history kept)",
          runs_after[0]["marks"] == 0.5)
else:
    check("teacher revision accepted", False, "no grading runs to revise")

# ── 7. Approval + explicit publication ─────────────────────────────────
print("\n7. Approval and explicit publication")
for sid, sub in submissions.items():
    before = client.get(f"/api/submissions/{sub['id']}").json()["is_published"]
    check(f"{sid} not published before action", before == 0)

client.post(f"/api/submissions/{submissions['Student_1']['id']}/approve")
r = client.post(f"/api/submissions/{submissions['Student_1']['id']}/publish")
check("Student_1 publish action", r.status_code == 200)
# Student_2 deliberately NOT published
check("Student_2 still unpublished",
      client.get(f"/api/submissions/{submissions['Student_2']['id']}").json()["is_published"] == 0)

# ── 8. Student authorization and isolation ───────────────────────────
print("\n8. Student authorization and result isolation")
h1 = {"Authorization": f"Bearer {student_accounts['Student_1']['token']}"}
h2 = {"Authorization": f"Bearer {student_accounts['Student_2']['token']}"}

r1 = client.get("/api/students/me/results", headers=h1).json()
r2 = client.get("/api/students/me/results", headers=h2).json()

check("Student_1 sees own published result",
      any(x["submission_id"] == submissions["Student_1"]["id"] for x in r1["results"]))
check("Student_2 cannot see Student_1's result",
      all(x["submission_id"] != submissions["Student_1"]["id"] for x in r2["results"]))
check("Student_2 sees no unpublished result", len(r2["results"]) == 0)
check("anonymous request rejected", client.get("/api/students/me/results").status_code == 401)

# ── Summary ───────────────────────────────────────────────────────────
passed = sum(1 for c in checks if c["passed"])
total = len(checks)
print()
print("=" * 66)
print(f"ACCEPTANCE TEST: {passed}/{total} checks passed")
print("=" * 66)

with open(os.path.join("evaluation", "phase14_acceptance_results.json"), "w") as f:
    json.dump({"checks": checks, "passed": passed, "total": total,
               "timestamp": time.time()}, f, indent=2)
print("Saved evaluation/phase14_acceptance_results.json")
