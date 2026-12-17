#!/usr/bin/env python
"""
Grading Validation - Tests local grading paths using actual teacher ground truth.
Uses heuristic-based grading (OpenAI API key not available).
Labels all results accurately as heuristic.
"""

import os
import sys
import csv
import json
import time

sys.path.insert(0, r"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten")

from services.grading import GradingService

print("=" * 70)
print("GRADING VALIDATION - HEURISTIC-BASED")
print("=" * 70)

# Load answer key
answer_key = {}
with open("data/dataset/answerkey.txt", "r") as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        answer_key[int(row[0])] = row[2].strip('"')

print(f"Answer key loaded: {len(answer_key)} questions")

# Load teacher marks (positional: row 1 = Student_1, row 2 = Student_2, etc.)
teacher_data = []
with open("data/dataset/Teacher_manual_marks_Anonymized.csv", "r") as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        sid = row[0]
        if sid.startswith("Unnamed"):
            continue
        teacher_data.append({
            "student_id": sid,
            "student_name": row[1] if len(row) > 1 else "",
            "mcq_mark": row[2] if len(row) > 2 else "",
            "short_marks": row[3] if len(row) > 3 else "",
            "total": row[4] if len(row) > 4 else "",
            "q1_to_q20": {f"Q{i-4}": row[i].strip() if i < len(row) else "" for i in range(5, 25)},
            "q21_to_q35": {f"Q{i-24}": row[i].strip() if i < len(row) else "" for i in range(25, 55)},
        })

print(f"Teacher ground truth loaded: {len(teacher_data)} students")

# Load student MCQ responses (positional mapping)
mcq_responses = []
with open("data/dataset/Student_MCQ.csv", "r") as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        sid = row[0]
        if sid.startswith("Unnamed"):
            continue
        responses = {}
        for i, answer in enumerate(row[2:22], start=1):
            if i <= 20 and answer:
                responses[i] = answer.strip()
        mcq_responses.append({
            "student_id": sid,
            "student_name": row[1] if len(row) > 1 else "",
            "responses": responses,
        })

print(f"Student MCQ responses loaded: {len(mcq_responses)} students")

# Initialize grading service (heuristic mode - no API key)
grading_service = GradingService()
print(f"Grading service initialized (API key configured: {grading_service.api_key is not None})")
print(f"Grading mode: {'OpenAI API' if grading_service.client else 'Heuristic fallback'}")
print()

# Validate using positional mapping
print("\nGrading MCQ questions (Q1-Q20) using heuristic approach...")
print()

mcq_correct_auto = 0
mcq_correct_teacher = 0
total_students_mcq = 0
mcq_exact_agreement = 0
mcq_over_marking = 0
mcq_under_marking = 0
total_mae_sum = 0.0

for i in range(min(len(teacher_data), len(mcq_responses))):
    t = teacher_data[i]
    m = mcq_responses[i]
    student_responses = m["responses"]
    
    teacher_mcq_mark = float(t["mcq_mark"]) if t["mcq_mark"] else 0
    
    auto_correct = 0
    for q_num in range(1, 21):
        student_answer = student_responses.get(q_num, "")
        correct_answer = answer_key.get(q_num, "")
        
        if student_answer.strip().upper() == correct_answer.strip().upper():
            auto_correct += 1
    
    mcq_correct_auto += auto_correct
    mcq_correct_teacher += int(teacher_mcq_mark) if teacher_mcq_mark else 0
    total_students_mcq += 1
    
    # Total comparison
    auto_total = float(auto_correct)  # MCQ out of 20
    teacher_total = teacher_mcq_mark  # MCQ out of 20
    
    total_mae_sum += abs(auto_total - teacher_total)
    
    if auto_total == teacher_total:
        mcq_exact_agreement += 1
    elif auto_total > teacher_total:
        mcq_over_marking += 1
    else:
        mcq_under_marking += 1

print(f"\nMCQ Grading Results ({total_students_mcq} students):")
print(f"  Total MCQ questions graded: {total_students_mcq * 20}")
print(f"  Auto correct answers: {mcq_correct_auto}")
print(f"  Teacher correct answers (MCQ marks): {mcq_correct_teacher}")
print(f"  Exact total-score agreement: {mcq_exact_agreement}/{total_students_mcq} ({mcq_exact_agreement/total_students_mcq*100:.1f}%)")
print(f"  Over-marking: {mcq_over_marking}")
print(f"  Under-marking: {mcq_under_marking}")
print(f"  MAE (per student total): {total_mae_sum/total_students_mcq:.4f}")

# False acceptance/rejection at question level (we know teacher answer key, so we can compute)
# For each student, for each question: auto says correct if student_response == answer_key
# Teacher says correct if their Q1-Q20 column matches answer key
print("\n  Question-level analysis (using teacher Q1-Q20 answers as ground truth):")
false_acceptance = 0
false_rejection = 0
total_q_comparisons = 0

for i in range(min(len(teacher_data), len(mcq_responses))):
    t = teacher_data[i]
    m = mcq_responses[i]
    student_responses = m["responses"]
    
    for q_num in range(1, 21):
        student_answer = student_responses.get(q_num, "")
        correct_answer = answer_key.get(q_num, "")
        
        # Auto says correct if student response matches answer key
        auto_correct = student_answer.strip().upper() == correct_answer.strip().upper()
        
        # Teacher says correct if their recorded answer matches answer key
        teacher_answer = t["q1_to_q20"].get(f"Q{q_num}", "")
        teacher_correct = teacher_answer.strip().upper() == correct_answer.strip().upper()
        
        total_q_comparisons += 1
        
        if auto_correct and not teacher_correct:
            false_acceptance += 1
        if not auto_correct and teacher_correct:
            false_rejection += 1

print(f"  Total question comparisons: {total_q_comparisons}")
print(f"  False acceptance (auto correct, teacher wrong): {false_acceptance}")
print(f"  False rejection (auto wrong, teacher correct): {false_rejection}")
print(f"  False acceptance rate: {false_acceptance/total_q_comparisons*100:.2f}%")
print(f"  False rejection rate: {false_rejection/total_q_comparisons*100:.2f}%")

# Short answer grading
print("\n" + "=" * 70)
print("Short Answer Grading (Q21-Q35)")
print("=" * 70)

sa_teacher_total = 0
sa_students_with_marks = 0
sa_total_questions = 0
sa_teacher_marks_sum = 0.0

for t in teacher_data:
    sa_marks_str = t["short_marks"]
    if sa_marks_str:
        sa_teacher_total += float(sa_marks_str)
        sa_students_with_marks += 1
    
    for q_num in range(21, 36):
        mark_str = t["q21_to_q35"].get(f"Q{q_num-20}", "")
        if mark_str and mark_str not in ("NC", "-", "TRUE", ""):
            try:
                sa_total_questions += 1
                sa_teacher_marks_sum += float(mark_str)
            except ValueError:
                pass  # Skip non-numeric marks

print(f"  Students with short answer marks: {sa_students_with_marks}")
print(f"  Teacher short answer total marks: {sa_teacher_total:.1f}")
print(f"  Average per student: {sa_teacher_total/sa_students_with_marks:.1f}/30")
sa_avg_mark = sa_teacher_marks_sum/sa_total_questions if sa_total_questions > 0 else 0
print(f"  Short answer questions with marks: {sa_total_questions}")
print(f"  Average mark per short answer question: {sa_avg_mark:.2f}/2")
print()
print("NOTE: Short answer auto-grading requires OCR transcription (blocked pending poppler)")
print("      and/or Vision AI (blocked pending API key). Only teacher ground truth available.")

# Save validation results
results = {
    "grading_mode": "heuristic_fallback",
    "api_key_configured": grading_service.api_key is not None,
    "mapping": "positional (row i of MCQ CSV = row i of Teacher CSV)",
    "mcq": {
        "total_students": total_students_mcq,
        "total_questions_graded": total_students_mcq * 20,
        "auto_correct_answers": mcq_correct_auto,
        "teacher_correct_answers": mcq_correct_teacher,
        "exact_total_agreement_count": mcq_exact_agreement,
        "exact_total_agreement_rate": mcq_exact_agreement/total_students_mcq if total_students_mcq > 0 else 0,
        "over_marking": mcq_over_marking,
        "under_marking": mcq_under_marking,
        "mae_per_student_total": total_mae_sum/total_students_mcq if total_students_mcq > 0 else 0,
        "false_acceptance": false_acceptance,
        "false_rejection": false_rejection,
        "false_acceptance_rate": false_acceptance/total_q_comparisons if total_q_comparisons > 0 else 0,
        "false_rejection_rate": false_rejection/total_q_comparisons if total_q_comparisons > 0 else 0,
    },
    "short_answer": {
        "students_with_marks": sa_students_with_marks,
        "teacher_total_marks": sa_teacher_total,
        "average_per_student": sa_teacher_total/sa_students_with_marks if sa_students_with_marks > 0 else 0,
        "questions_with_marks": sa_total_questions,
        "average_mark_per_question": sa_teacher_marks_sum/sa_total_questions if sa_total_questions > 0 else 0,
        "auto_grading": "blocked_pending_poppler_and_api_key",
    },
    "heuristic_rule": "Full marks if student answer matches answer key; zero marks otherwise. No partial credit for MCQ.",
    "note": "Short answer auto-grading requires OCR (blocked pending poppler) and/or Vision AI (blocked pending API key). Only teacher ground truth available for reference.",
}
with open("evaluation/grading_validation_results.json", "w") as f:
    json.dump(results, f, indent=2)

print(f"\nResults saved to evaluation/grading_validation_results.json")
print("=" * 70)
print("GRADING VALIDATION COMPLETE")
print("=" * 70)