#!/usr/bin/env python
"""Phase 14 Task 2 - diagnose MCQ grading errors against teacher ground truth.

Verifies:
- positional student mapping between Student_MCQ.csv and Teacher CSV
- per-student and per-question error classification
Writes evaluation/phase14_mcq_diagnosis.json
"""

import csv
import json
import os
from collections import Counter

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

DATASET = os.path.join("data", "dataset")


def read_csv_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


# ---- answer key -------------------------------------------------------
answer_key = {}
for row in read_csv_rows(os.path.join(DATASET, "answerkey.txt"))[1:]:
    if len(row) >= 3:
        answer_key[int(row[0])] = row[2].strip('"')

# ---- student MCQ responses -------------------------------------------
mcq_rows = read_csv_rows(os.path.join(DATASET, "Student_MCQ.csv"))[1:]
mcq_students = []
for row in mcq_rows:
    if not row or row[0].startswith("Unnamed"):
        continue
    responses = {}
    for i, a in enumerate(row[2:22], start=1):
        if i <= 20:
            responses[i] = (a or "").strip().upper()
    mcq_students.append({"id": row[0], "name": row[1], "responses": responses})

# ---- teacher marks ---------------------------------------------------
teacher_rows = read_csv_rows(os.path.join(DATASET, "Teacher_manual_marks_Anonymized.csv"))[1:]
teacher_students = []
for row in teacher_rows:
    if not row or row[0].startswith("Unnamed"):
        continue
    teacher_students.append({
        "id": row[0],
        "mcq_mark": row[2],
        "total": row[4],
        "q_answers": {i - 4: (row[i] or "").strip().upper() for i in range(5, 25)},
    })

print(f"MCQ students: {len(mcq_students)}")
print(f"Teacher students: {len(teacher_students)}")

# ---- mapping verification -------------------------------------------
# If the positional mapping is correct, the teacher's recorded Q1-Q20
# answers must match the student's own MCQ responses row by row.
mapping_matches = 0
mapping_total = 0
mapping_mismatch_students = []
for i in range(min(len(mcq_students), len(teacher_students))):
    s, t = mcq_students[i], teacher_students[i]
    student_answers = [s["responses"].get(q, "") for q in range(1, 21)]
    teacher_answers = [t["q_answers"].get(q, "") for q in range(1, 21)]
    row_matches = sum(1 for a, b in zip(student_answers, teacher_answers) if a == b and a)
    mapping_total += 20
    mapping_matches += row_matches
    if row_matches < 18:  # tolerate 2 blanks
        mapping_mismatch_students.append(
            {"row": i, "student_id": s["id"], "teacher_id": t["id"], "matches": row_matches}
        )

print()
print(f"Positional mapping consistency: {mapping_matches}/{mapping_total} answers match "
      f"({mapping_matches / mapping_total * 100:.1f}%)")
print(f"Rows with <18/20 matches: {len(mapping_mismatch_students)}")
for m in mapping_mismatch_students[:10]:
    print(f"  row {m['row']}: student={m['student_id']} teacher={m['teacher_id']} matches={m['matches']}")

# ---- grading diagnosis ----------------------------------------------
per_student = []
error_categories = Counter()
total_abs_diff = 0.0
exact = 0

for i in range(min(len(mcq_students), len(teacher_students))):
    s, t = mcq_students[i], teacher_students[i]
    auto = sum(
        1 for q in range(1, 21)
        if s["responses"].get(q, "") == answer_key.get(q, "").strip().upper()
        and s["responses"].get(q, "") != ""
    )
    teacher = float(t["mcq_mark"]) if t["mcq_mark"] else 0.0
    diff = auto - teacher
    total_abs_diff += abs(diff)
    if diff == 0:
        exact += 1
    elif diff > 0:
        error_categories["over_marked_total"] += 1
    else:
        error_categories["under_marked_total"] += 1

    # classify per-question errors: teacher answered (non-empty), compare
    # teacher's own answer correctness vs the key vs the student's answer
    for q in range(1, 21):
        student_ans = s["responses"].get(q, "")
        teacher_ans = t["q_answers"].get(q, "")
        key = answer_key.get(q, "").strip().upper()

        if not student_ans:
            error_categories["missing_student_answer"] += 1
            continue
        if student_ans not in ("A", "B", "C", "D"):
            error_categories["invalid_student_answer"] += 1
            continue
        if student_ans != teacher_ans and teacher_ans:
            error_categories["student_vs_teacher_answer_disagree"] += 1
        # auto correctness vs teacher-answer correctness
        auto_ok = student_ans == key
        teacher_ok = teacher_ans == key
        if auto_ok and not teacher_ok:
            error_categories["false_acceptance_vs_teacher_answer"] += 1
        if not auto_ok and teacher_ok:
            error_categories["false_rejection_vs_teacher_answer"] += 1

    per_student.append({
        "row": i, "student_id": s["id"], "teacher_id": t["id"],
        "auto_mcq": auto, "teacher_mcq": teacher, "diff": diff,
    })

n = len(per_student)
result = {
    "students": n,
    "questions": n * 20,
    "mapping_consistency": {
        "answers_matched": mapping_matches,
        "answers_total": mapping_total,
        "match_rate": mapping_matches / mapping_total,
        "mismatched_rows": mapping_mismatch_students,
    },
    "grading": {
        "exact_agreement": exact,
        "exact_agreement_rate": exact / n,
        "mae": total_abs_diff / n,
        "error_categories": dict(error_categories),
    },
    "per_student": per_student,
}

with open(os.path.join("evaluation", "phase14_mcq_diagnosis.json"), "w") as f:
    json.dump(result, f, indent=2)

print()
print(f"Exact agreement: {exact}/{n} ({exact / n * 100:.1f}%)")
print(f"MAE: {total_abs_diff / n:.2f}/20")
print()
print("Error categories (question level):")
for cat, count in error_categories.most_common():
    print(f"  {cat}: {count}")
print()
print("Saved evaluation/phase14_mcq_diagnosis.json")
