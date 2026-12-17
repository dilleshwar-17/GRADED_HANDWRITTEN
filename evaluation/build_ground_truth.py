"""Phase 5: Build ground truth for all 50 students x 35 questions.

Sources (all under data/dataset/):
  - Teacher_manual_marks_Anonymized.csv : Student_1..Student_50 IDs (match PDF
    filenames), per-question MCQ letters (Q1-20), per-question teacher-awarded
    short-answer marks (Q21-35), and teacher totals (MCQ mark / 2 marks / total).
  - Student_MCQ.csv                     : numeric IDs + names + Q1-20 letters.
    Row order corresponds to Student_N (verified programmatically below).
  - answerkey.txt                       : correct answers (letters / reference text).

Outputs:
  - evaluation/ground_truth.json        : 1750 entries.
      MCQ entries are fully populated from the dataset (reliable).
      Short-answer entries carry teacher marks but empty transcription fields
      pending human/vision transcription (ground_truth_source marks this).
  - evaluation/ground_truth_quality.json: data-quality report, incl. the
    teacher-vs-key MCQ marking discrepancy and per-student teacher totals.

No student names are copied anywhere (privacy: dataset IDs only).
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = EVAL_DIR.parent
DATASET_DIR = PROJECT_ROOT / "data" / "dataset"

NUM_MCQ = 20
NUM_SHORT = 15
NUM_QUESTIONS = NUM_MCQ + NUM_SHORT  # 35
MCQ_MAX_MARKS = 1.0
SHORT_MAX_MARKS = 2.0


def load_answer_key() -> dict[int, dict]:
    """question_number -> {type, correct_answer}"""
    key: dict[int, dict] = {}
    with open(DATASET_DIR / "answerkey.txt", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert header[:3] == ["Question_Number", "Type", "Correct_Answer"], header
        for row in reader:
            if not row or not row[0].strip():
                continue
            qnum = int(row[0])
            key[qnum] = {"type": row[1].strip(), "correct_answer": row[2].strip()}
    assert len(key) == NUM_QUESTIONS, f"answer key has {len(key)} questions"
    return key


def load_teacher_marks() -> tuple[dict[str, dict], list[str]]:
    """Returns (student_id -> record, ordered_student_ids)."""
    students: dict[str, dict] = {}
    order: list[str] = []
    with open(
        DATASET_DIR / "Teacher_manual_marks_Anonymized.csv", newline="", encoding="utf-8"
    ) as f:
        reader = csv.reader(f)
        header = next(reader)
        # Columns: 0=Student_ID, 1=Name, 2=MCQ mark, 3=2 marks, 4=total,
        #          5..24 = Q1..Q20 letters, 25..39 = Q21..Q35 short marks.
        assert header[0] == "Student_ID", header
        for row in reader:
            if not row or not row[0].strip():
                continue
            sid = row[0].strip()
            letters = [c.strip().upper() for c in row[5:25]]
            short_raw = [c.strip() for c in row[25:40]]
            short_marks: list[float | None] = []
            for c in short_raw:
                c = c.upper().strip()
                if c == "" or c in {"NC", "NM"}:
                    short_marks.append(None)  # blank/NC/NM = not attempted / not marked
                else:
                    short_marks.append(float(c))
            students[sid] = {
                "mcq_letters": letters,
                "short_marks": short_marks,
                "teacher_mcq_total": float(row[2]),
                "teacher_short_total": float(row[3]),
                "teacher_total": float(row[4]),
            }
            order.append(sid)
    return students, order


def load_student_mcq() -> list[dict]:
    """Rows of the MCQ CSV; row i (0-based) corresponds to Student_{i+1}."""
    rows: list[dict] = []
    with open(DATASET_DIR / "Student_MCQ.csv", newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = next(reader)
        assert header[2:22] == [str(i) for i in range(1, 21)], header[:22]
        for row in reader:
            if not row or not row[0].strip():
                continue
            rows.append(
                {
                    "numeric_id": row[0].strip(),
                    "letters": [c.strip().upper() for c in row[2:22]],
                }
            )
    return rows


def main() -> int:
    answer_key = load_answer_key()
    teacher, teacher_order = load_teacher_marks()
    mcq_rows = load_student_mcq()

    problems: list[str] = []

    # --- Correspondence check: Student_MCQ.csv row i <-> Student_{i+1} -------
    if len(mcq_rows) != len(teacher_order):
        problems.append(
            f"MCQ CSV has {len(mcq_rows)} rows but teacher CSV has {len(teacher_order)}"
        )
    mcq_letter_mismatches: list[dict] = []
    for i, sid in enumerate(teacher_order):
        if i >= len(mcq_rows):
            break
        t_letters = teacher[sid]["mcq_letters"]
        m_letters = mcq_rows[i]["letters"]
        for q in range(NUM_MCQ):
            if t_letters[q] != m_letters[q]:
                mcq_letter_mismatches.append(
                    {
                        "student_id": sid,
                        "question_id": f"Q{q + 1}",
                        "teacher_csv": t_letters[q],
                        "mcq_csv": m_letters[q],
                    }
                )
    if mcq_letter_mismatches:
        problems.append(
            f"{len(mcq_letter_mismatches)} letter mismatches between the two CSVs"
        )

    # --- Teacher MCQ totals vs answer-key-derived scoring --------------------
    # The teacher CSV records only a per-student MCQ total, not per-question
    # marks. Key-derived per-question marks are the only reproducible choice;
    # disagreements between the teacher's totals and the key are reported.
    mcq_total_discrepancies: list[dict] = []
    for sid in teacher_order:
        rec = teacher[sid]
        derived = sum(
            1.0
            for q in range(NUM_MCQ)
            if rec["mcq_letters"][q]
            == answer_key[q + 1]["correct_answer"].upper()
        )
        rec["key_derived_mcq_total"] = derived
        if abs(derived - rec["teacher_mcq_total"]) > 1e-9:
            mcq_total_discrepancies.append(
                {
                    "student_id": sid,
                    "teacher_mcq_total": rec["teacher_mcq_total"],
                    "key_derived_mcq_total": derived,
                }
            )

    # --- Build the 1750 ground-truth entries ---------------------------------
    entries: list[dict] = []
    for sid in teacher_order:
        rec = teacher[sid]
        for q in range(1, NUM_QUESTIONS + 1):
            qid = f"Q{q}"
            k = answer_key[q]
            if k["type"] == "MCQ":
                student_answer = rec["mcq_letters"][q - 1]
                correct = k["correct_answer"].upper()
                entries.append(
                    {
                        "student_id": sid,
                        "question_id": qid,
                        "question_type": "MCQ",
                        "maximum_marks": MCQ_MAX_MARKS,
                        "correct_answer": correct,
                        "student_answer": student_answer,
                        "human_transcription": student_answer,
                        "teacher_marks": (
                            1.0 if student_answer == correct else 0.0
                        ),
                        "ground_truth_source": "dataset_csv_answer_key",
                    }
                )
            else:
                mark = rec["short_marks"][q - NUM_MCQ - 1]
                entries.append(
                    {
                        "student_id": sid,
                        "question_id": qid,
                        "question_type": "Short_Answer",
                        "maximum_marks": SHORT_MAX_MARKS,
                        "correct_answer": k["correct_answer"],
                        "student_answer": "",  # pending transcription (Phase 8)
                        "human_transcription": "",  # pending human verification
                        "teacher_marks": mark if mark is not None else 0.0,
                        "teacher_marks_blank": mark is None,
                        "ground_truth_source": "pending_transcription",
                    }
                )

    expected = len(teacher_order) * NUM_QUESTIONS
    assert len(entries) == expected, f"{len(entries)} != {expected}"

    out_gt = EVAL_DIR / "ground_truth.json"
    out_gt.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")

    # --- Quality report -------------------------------------------------------
    blank_short = sum(
        1 for e in entries if e["question_type"] == "Short_Answer" and e["teacher_marks_blank"]
    )
    quality = {
        "students": len(teacher_order),
        "entries": len(entries),
        "mcq_entries": sum(1 for e in entries if e["question_type"] == "MCQ"),
        "short_entries": sum(1 for e in entries if e["question_type"] == "Short_Answer"),
        "csv_letter_mismatches": mcq_letter_mismatches,
        "teacher_vs_key_mcq_total_discrepancies": mcq_total_discrepancies,
        "n_teacher_vs_key_discrepancies": len(mcq_total_discrepancies),
        "blank_short_answer_marks": blank_short,
        "problems": problems,
        "teacher_totals": {
            sid: {
                "mcq": teacher[sid]["teacher_mcq_total"],
                "short": teacher[sid]["teacher_short_total"],
                "total": teacher[sid]["teacher_total"],
                "key_derived_mcq": teacher[sid]["key_derived_mcq_total"],
            }
            for sid in teacher_order
        },
    }
    (EVAL_DIR / "ground_truth_quality.json").write_text(
        json.dumps(quality, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"students={len(teacher_order)} entries={len(entries)}")
    print(f"mcq_letter_mismatches={len(mcq_letter_mismatches)}")
    print(f"teacher_vs_key_mcq_discrepancies={len(mcq_total_discrepancies)}")
    print(f"blank_short_marks={blank_short}")
    if problems:
        print("PROBLEMS:", *problems, sep="\n  ")
    print(f"wrote {out_gt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
