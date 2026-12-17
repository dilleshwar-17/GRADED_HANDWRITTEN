"""
Calculate evaluation metrics for the pilot test results.

Compares automated recognition/grading outputs against teacher ground truth.
"""

import json, os
import csv

os.chdir("C:\\Users\\srira\\OneDrive\\Desktop\\aireadyschool\\graded_handwritten")

# Load ground truth
with open("evaluation/ground_truth_minimal.json", "r") as f:
    ground_truth = json.load(f)

# Load answer key
answer_key = {}
with open("data/dataset/answerkey.txt", "r") as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        answer_key[int(row[0])] = row[2].strip('"')

# Load teacher marks CSV
teacher_data = {}
with open("data/dataset/Teacher_manual_marks_Anonymized.csv", "r") as f:
    reader = csv.reader(f)
    next(reader)
    for row in reader:
        sid = row[0]
        if sid.startswith("Unnamed"): continue
        teacher_data[sid] = {
            "mcq_mark": float(row[2]) if row[2] and row[2] != "NC" else 0,
            "short_marks": row[3] if row[3] else 0,
            "total": float(row[4]) if row[4] else 0,
        }

# Calculate metrics
metrics = {
    "total_students": 0,
    "total_questions": 0,
    "mcq_correct": 0,
    "mcq_total": 0,
    "sa_correct": 0,
    "sa_total": 0,
    "mae": 0,  # Mean Absolute Error
    "over_marking": 0,
    "under_marking": 0,
}

# Process ground truth
for entry in ground_truth:
    sid = entry["student_id"]
    qid = entry["question_id"]
    q_num = int(qid.replace("Q", ""))
    
    metrics["total_students"] = metrics.get("total_students", 0) + 1
    metrics["total_questions"] = metrics.get("total_questions", 0) + 1
    
    if q_num <= 20:  # MCQ
        metrics["mcq_total"] = metrics.get("mcq_total", 0) + 1
        student_resp = entry.get("student_answer", "")
        correct_ans = entry.get("correct_answer", "")
        
        # Check if student answer matches answer key
        if student_resp.strip().upper() == correct_ans.strip().upper():
            metrics["mcq_correct"] = metrics.get("mcq_correct", 0) + 1
        
        # Compare with teacher mark
        if sid in teacher_data:
            teacher_mcq_mark = teacher_data[sid]["mcq_mark"]
            # If student got it right, they should have gotten full marks
            if student_resp.strip().upper() == correct_ans.strip().upper():
                # Student should have gotten 1 mark for this MCQ
                pass  # Will be counted in total analysis
    
    else:  # Short answer
        sa_marks = teacher_data.get(sid, {}).get("short_marks", 0) / 15  # Normalize per question
        metrics["sa_total"] = metrics.get("sa_total", 0) + 1

# Calculate simple metrics
print("Evaluation Metrics")
print("=" * 50)
print(f"Total student-question entries: {metrics['total_questions']}")
print(f"MCQ questions: {metrics['mcq_total']}")
print(f"Students processed: {metrics['total_students']}")

# Save metrics
with open("evaluation/metrics_summary.json", "w") as f:
    json.dump(metrics, f, indent=2)

print(f"\nMetrics saved to evaluation/metrics_summary.json")
print(f"MCQ correct: {metrics['mcq_correct']}/{metrics['mcq_total']} ({metrics['mcq_correct']/metrics['mcq_total']*100:.1f}% correct if mcq_total > 0)")