#!/usr/bin/env python
"""Phase 10-11: Grading Evaluation using Tesseract transcription + ground truth.

Computes FAR/FRR, over/under marking for MCQ questions using:
- Tesseract recognized text (Approach A)
- Ground truth: teacher_marks (from CSV) and key-derived correct/incorrect
"""

import json
import os
import sys
import re
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

EVAL_DIR = os.path.dirname(os.path.abspath(__file__))
RESULTS_DIR = os.path.join(EVAL_DIR, "results", "tesseract")
GROUND_TRUTH_PATH = os.path.join(EVAL_DIR, "ground_truth.json")


def load_ground_truth():
    with open(GROUND_TRUTH_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)


def load_tesseract_results():
    results = []
    for f in sorted(os.listdir(RESULTS_DIR)):
        if f == "summary.json":
            continue
        if f.endswith('.json'):
            try:
                with open(os.path.join(RESULTS_DIR, f), 'r', encoding='utf-8') as fh:
                    results.append(json.load(fh))
            except Exception as e:
                print(f"Error loading {f}: {e}")
    return results


def extract_mcq_answers_from_text(text):
    """Extract MCQ answers A/B/C/D from OCR text."""
    # Look for patterns like "1. A", "Q1: B", "1 A", etc.
    answers = {}
    lines = text.split('\n')
    for line in lines:
        line = line.strip().upper()
        # Pattern: Q1 A, 1. A, 1 A, etc.
        m = re.search(r'(?:Q?(\d+))[\.:\s]+([ABCD])', line)
        if m:
            q_num = int(m.group(1))
            if 1 <= q_num <= 20:
                answers[f"Q{q_num}"] = m.group(2)
    return answers


def evaluate_mcq_grading(gt, tesseract_results):
    """Evaluate MCQ grading: compare Tesseract-derived answers to ground truth."""

    # Build ground truth by student
    gt_by_student = defaultdict(dict)
    for e in gt:
        if e['question_type'] == 'MCQ':
            gt_by_student[e['student_id']][e['question_id']] = {
                'correct_answer': e['correct_answer'],
                'student_answer': e['student_answer'],
                'teacher_marks': e['teacher_marks'],
                'key_derived_marks': 1.0 if e['student_answer'] == e['correct_answer'] else 0.0
            }

    # Build Tesseract results by student+condition
    troc_by_student = defaultdict(lambda: defaultdict(dict))
    for r in tesseract_results:
        if r.get('error_information'):
            continue
        sid = r['student_id']
        cond = r['condition']
        text = r.get('recognized_text', '')
        answers = extract_mcq_answers_from_text(text)
        for qid, ans in answers.items():
            troc_by_student[sid][cond][qid] = ans

    print("MCQ GRADING EVALUATION")
    print("=" * 60)

    # Per-condition evaluation
    conditions = ["original", "dark", "skewed", "blurred", "noisy", "combined"]

    for cond in conditions:
        print(f"\n--- Condition: {cond} ---")

        total_q = 0
        correct_by_ocr = 0  # OCR answer matches student's actual answer
        correct_by_key = 0  # OCR answer matches correct answer key
        teacher_marks_sum = 0
        ocr_marks_sum = 0
        key_marks_sum = 0

        # FAR/FRR tracking
        # FRR: teacher gave marks but OCR says wrong
        # FAR: teacher gave 0 but OCR says correct
        frr_count = 0
        far_count = 0

        over_mark = 0
        under_mark = 0

        for sid, gt_answers in gt_by_student.items():
            ocr_answers = troc_by_student.get(sid, {}).get(cond, {})

            for qid, gt_info in gt_answers.items():
                total_q += 1
                teacher_m = gt_info['teacher_marks']
                key_m = gt_info['key_derived_marks']
                student_ans = gt_info['student_answer']
                correct_ans = gt_info['correct_answer']

                ocr_ans = ocr_answers.get(qid)

                teacher_marks_sum += teacher_m
                key_marks_sum += key_m

                if ocr_ans is not None:
                    # OCR-derived marks: 1 if OCR answer == correct key, else 0
                    ocr_m = 1.0 if ocr_ans == correct_ans else 0.0
                    ocr_marks_sum += ocr_m

                    # Accuracy: OCR extracted student's actual answer
                    if ocr_ans == student_ans:
                        correct_by_ocr += 1

                    # Accuracy: OCR extracted correct answer
                    if ocr_ans == correct_ans:
                        correct_by_key += 1

                    # FAR: teacher 0, OCR 1 (false accept)
                    if teacher_m == 0.0 and ocr_m == 1.0:
                        far_count += 1

                    # FRR: teacher 1, OCR 0 (false reject)
                    if teacher_m == 1.0 and ocr_m == 0.0:
                        frr_count += 1

                    # Over/under marking
                    if ocr_m > teacher_m:
                        over_mark += 1
                    elif ocr_m < teacher_m:
                        under_mark += 1

        if total_q > 0:
            print(f"  Total MCQ evaluated: {total_q}")
            print(f"  OCR matches student answer: {correct_by_ocr}/{total_q} ({correct_by_ocr/total_q:.1%})")
            print(f"  OCR matches correct key: {correct_by_key}/{total_q} ({correct_by_key/total_q:.1%})")
            print(f"  Teacher marks sum: {teacher_marks_sum:.1f}")
            print(f"  Key-derived marks sum: {key_marks_sum:.1f}")
            print(f"  OCR-derived marks sum: {ocr_marks_sum:.1f}")
            print(f"  FAR (false accept): {far_count}")
            print(f"  FRR (false reject): {frr_count}")
            print(f"  Over-marking: {over_mark}")
            print(f"  Under-marking: {under_mark}")


def main():
    print("Loading data...")
    gt = load_ground_truth()
    results = load_tesseract_results()

    print(f"Ground truth: {len(gt)} entries")
    print(f"Tesseract results: {len(results)}")

    evaluate_mcq_grading(gt, results)


if __name__ == "__main__":
    main()
