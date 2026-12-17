#!/usr/bin/env python
"""Phase 14 - decompose the teacher-vs-auto MCQ gap.

For each student:
  auto    = count(student answer == key)
  t_exact = count(teacher-recorded answer == key)
  t_mark  = teacher MCQ mark

If t_mark ~= t_exact, the teacher marks are internally consistent and the
auto-teacher gap is fully explained by answer differences.
If t_mark > t_exact, the teacher awarded marks beyond exact matches
(leniency / partial credit / manual interpretation) - not a grading bug.
"""

import csv
import json
import os
from collections import Counter

os.chdir(os.path.dirname(os.path.abspath(__file__)))
DATASET = os.path.join("data", "dataset")


def rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.reader(f))


answer_key = {int(r[0]): r[2].strip('"').upper() for r in rows(os.path.join(DATASET, "answerkey.txt"))[1:] if len(r) >= 3}

mcq = []
for r in rows(os.path.join(DATASET, "Student_MCQ.csv"))[1:]:
    if r and not r[0].startswith("Unnamed"):
        mcq.append({int(i): (a or "").strip().upper() for i, a in enumerate(r[2:22], start=1) if i <= 20})

teacher = []
for r in rows(os.path.join(DATASET, "Teacher_manual_marks_Anonymized.csv"))[1:]:
    if r and not r[0].startswith("Unnamed"):
        teacher.append({
            "mark": float(r[2]) if r[2] else 0.0,
            "answers": {i - 4: (r[i] or "").strip().upper() for i in range(5, 25)},
        })

buckets = Counter()
examples = []
for i, (s_ans, t) in enumerate(zip(mcq, teacher)):
    auto = sum(1 for q in range(1, 21) if s_ans.get(q) and s_ans.get(q) == answer_key.get(q))
    t_exact = sum(1 for q in range(1, 21) if t["answers"].get(q) and t["answers"].get(q) == answer_key.get(q))
    t_mark = t["mark"]

    if t_mark == t_exact:
        buckets["teacher_mark_equals_exact_matches"] += 1
    elif t_mark > t_exact:
        buckets["teacher_mark_exceeds_exact_matches"] += 1
        examples.append({"row": i, "t_mark": t_mark, "t_exact": t_exact, "delta": t_mark - t_exact, "auto": auto})
    else:
        buckets["teacher_mark_below_exact_matches"] += 1

print("Teacher MCQ mark vs count of teacher-recorded exact matches:")
for k, v in buckets.items():
    print(f"  {k}: {v}")

print()
print("Examples where teacher mark exceeds exact matches:")
for e in examples[:10]:
    print(f"  row {e['row']}: teacher mark={e['t_mark']}, exact matches={e['t_exact']}, "
          f"delta=+{e['delta']}, auto={e['auto']}")

total_t = sum(t["mark"] for t in teacher)
total_exact_from_teacher_answers = sum(
    sum(1 for q in range(1, 21) if t["answers"].get(q) and t["answers"].get(q) == answer_key.get(q))
    for t in teacher
)
print()
print(f"Teacher MCQ total: {total_t}")
print(f"Exact matches using teacher-recorded answers: {total_exact_from_teacher_answers}")
print(f"Difference (teacher leniency beyond exact match): {total_t - total_exact_from_teacher_answers}")

with open(os.path.join("evaluation", "phase14_gap_decomposition.json"), "w") as f:
    json.dump({
        "buckets": dict(buckets),
        "teacher_mcq_total": total_t,
        "teacher_exact_matches": total_exact_from_teacher_answers,
        "leniency_gap": total_t - total_exact_from_teacher_answers,
    }, f, indent=2)
