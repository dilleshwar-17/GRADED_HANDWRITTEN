"""
Ground-Truth Dataset Import Script

Maps the real dataset files to a normalized ground-truth representation.

Sources mapped:
- Questions: Question.txt (Q1-Q35)
- Correct answers: answerkey.txt
- Student MCQ responses: Student_MCQ.csv
- Teacher reference marks: Teacher_manual_marks_Anonymized.csv

Determines what fields can be populated from actual data.
"""

import csv, os, json

os.chdir("C:\\Users\\srira\\OneDrive\\Desktop\\aireadyschool\\graded_handwritten")

# ============================================================
# 1. Parse Answer Key
# ============================================================
print("=" * 60)
print("PARSE ANSWER KEY")
print("=" * 60)

answer_key = {}  # question_num -> {"type": ..., "correct_answer": ...}
with open("data\\dataset\\answerkey.txt", "r") as f:
    reader = csv.reader(f)
    next(reader)  # skip header
    for row in reader:
        q_num = int(row[0])
        q_type = row[1]
        correct_answer = row[2].strip('"')  # remove quotes
        answer_key[q_num] = {"type": q_type, "correct_answer": correct_answer}

print(f"Total questions in answer key: {len(answer_key)}")
for q in sorted(answer_key.keys())[:5]:
    print(f"  Q{q}: {answer_key[q]}")
print("  ...")
for q in sorted(answer_key.keys())[-3:]:
    print(f"  Q{q}: {answer_key[q]}")

# ============================================================
# 2. Parse Student MCQ CSV
# ============================================================
print("\n" + "=" * 60)
print("PARSE STUDENT_MCQ.CSV")
print("=" * 60)

mcq_student_responses = {}  # student_id -> {q_num: student_answer}
with open("data\\dataset\\Student_MCQ.csv", "r") as f:
    reader = csv.reader(f)
    headers = next(reader)
    # print(f"Headers: {headers}")
    
    for row in reader:
        student_id = row[0]  # first column: Student ID (e.g., 1101901107 or Student_1)
        student_name = row[1]  # second column: Name
        # MCQ answers are in columns after name
        # Format: Q1 through Q20 answers (A, B, C, or D)
        # Then extra columns may follow
        
        # Skip rows where student_id is 'Unnamed: 0' (header row artifact)
        if student_id.startswith("Unnamed"):
            continue
            
        responses = {}
        # Columns 2 onward are Q1-Q20 answers (indices 2 to 21)
        for i, answer in enumerate(row[2:22], start=1):
            if i <= 20 and answer:  # Q1-Q20
                responses[i] = answer.strip()
        
        mcq_student_responses[student_id] = responses

print(f"Students with MCQ responses: {len(mcq_student_responses)}")
# Show first student
first_student = list(mcq_student_responses.keys())[0]
print(f"First student: {first_student}")
print(f"  MCQ Q1-Q5: {mcq_student_responses[first_student][:5]}")

# ============================================================
# 3. Parse Teacher Marks CSV
# ============================================================
print("\n" + "=" * 60)
print("PARSE TEACHER_MANUAL_MARKS_ANONYMIZED.CSV")
print("=" * 60)

teacher_marks = {}  # student_id -> {mark fields}
with open("data\\dataset\\Teacher_manual_marks_Anonymized.csv", "r") as f:
    reader = csv.reader(f)
    headers = next(reader)
    # print(f"Headers: {headers}")
    
    for row in reader:
        student_id = row[0]
        student_name = row[1]
        
        # Skip header row artifact
        if student_id.startswith("Unnamed"):
            continue
            
        marks = {
            "mcq_mark": row[2] if len(row) > 2 else None,  # MCQ mark (max 20)
            "short_answer_marks": row[3] if len(row) > 3 else None,  # 2_marks (max 30)
            "total": row[4] if len(row) > 4 else None,  # total (max 50)
        }
        
        # Q1-Q20 student answers (columns 5-24)
        q1_to_q20 = {}
        for i in range(5, 25):
            if i < len(row):
                q1_to_q20[f"Q{i-4}"] = row[i].strip()
        marks["q1_to_q20"] = q1_to_q20
        
        # Q21-Q35 short answer marks (columns 25-54)
        q21_to_q35 = {}
        for i in range(25, 55):
            if i < len(row):
                q21_to_q35[f"Q{i-24}"] = row[i].strip()
        marks["q21_to_q35"] = q21_to_q35
        
        teacher_marks[student_id] = marks

print(f"Students with teacher marks: {len(teacher_marks)}")
first_student = list(teacher_marks.keys())[0]
print(f"First student: {first_student}")
print(f"  MCQ mark: {teacher_marks[first_student]['mcq_mark']}")
print(f"  2_marks: {teacher_marks[first_student]['short_answer_marks']}")
print(f"  Total: {teacher_marks[first_student]['total']}")
print(f"  Q1-Q3: {list(teacher_marks[first_student]['q1_to_q20'].items())[:3]}")
print(f"  Q21-Q23: {list(teacher_marks[first_student]['q21_to_q35'].items())[:3]}")

# ============================================================
# 4. Build Normalized Ground-Truth
# ============================================================
print("\n" + "=" * 60)
print("BUILD NORMALIZED GROUND-TRUTH")
print("=" * 60)

ground_truth = []
student_ids = set(mcq_student_responses.keys()) & set(teacher_marks.keys())
print(f"Students present in BOTH MCQ and Teacher CSVs: {len(student_ids)}")

for sid in sorted(student_ids):
    gt_entry = {
        "student_id": sid,
        "question_id": None,
        "question_type": None,
        "student_answer": None,
        "human_transcription": None,
        "teacher_marks": None,
        "maximum_marks": None,
        "correct_answer": None,
        "ground_truth_source": None,
    }
    
    # Populate from answer key
    if sid in mcq_student_responses:
        student_responses = mcq_student_responses[sid]
    else:
        student_responses = {}
    
    # Process each question
    for q_num in range(1, 36):  # Q1-Q35
        entry = gt_entry.copy()
        entry["student_id"] = sid
        entry["question_id"] = f"Q{q_num}"
        entry["ground_truth_source"] = "dataset"
        
        if q_num <= 20:  # MCQ questions
            entry["question_type"] = "MCQ"
            entry["maximum_marks"] = 1
            correct = answer_key[q_num]["correct_answer"]
            entry["correct_answer"] = correct
            
            # Student's MCQ response
            student_resp = student_responses.get(q_num, "")
            entry["student_answer"] = student_resp
            
            # Teacher-marked answer (from CSV Q1-Q20)
            teacher_resp = teacher_marks[sid]["q1_to_q20"].get(f"Q{q_num}", "")
            entry["human_transcription"] = teacher_resp
            
            # Teacher-marked marks for this MCQ (aggregated as MCQ_mark)
            # But we can also compute per-MCQ if needed
            entry["teacher_marks"] = 1 if student_resp == correct else 0  # simple correctness
            entry["maximum_marks"] = 1
            
        else:  # Short answer questions (Q21-Q35)
            entry["question_type"] = "Short_Answer"
            entry["maximum_marks"] = 2
            correct = answer_key[q_num]["correct_answer"]
            entry["correct_answer"] = correct
            
            # Student answer from MCQ CSV (columns beyond Q20)
            # In Student_MCQ.csv, short answers may not be in the same format
            # Let's use teacher's marked marks instead
            teacher_short_marks = teacher_marks[sid]["q21_to_q35"].get(f"Q{q_num}", "")
            entry["student_answer"] = teacher_short_marks  # teacher-marked content
            
            # Human transcription from teacher's marked marks
            entry["human_transcription"] = teacher_short_marks
            
            # Teacher-marked marks for this short answer
            entry["teacher_marks"] = float(teacher_marks[sid]["q21_to_q35"].get(f"Q{q_num}", "0") or 0)
            entry["maximum_marks"] = 2
        
        ground_truth.append(entry)
    
print(f"Ground-truth entries created: {len(ground_truth)}")
mcq_entries = sum(1 for e in ground_truth if e["question_type"] == "MCQ")
sa_entries = sum(1 for e in ground_truth if e["question_type"] == "Short_Answer")
print(f"  MCQ entries: {mcq_entries}")
print(f"  Short Answer entries: {sa_entries}")

# Save ground truth
with open("evaluation\\ground_truth.json", "w") as f:
    json.dump(ground_truth, f, indent=2)

print(f"\nGround-truth saved to evaluation\\ground_truth.json")
print(f"Total entries: {len(ground_truth)}")
print(f"MCQ: {mcq_entries}, Short Answer: {sa_entries}")

# Print summary for first student
print(f"\nFirst student ground-truth summary:")
first = ground_truth[0]
print(f"  Student: {first['student_id']}")
print(f"  Type: {first['question_type']}")
print(f"  Max marks: {first['maximum_marks']}")
print(f"  Correct answer: {first['correct_answer'][:50] if first['correct_answer'] else 'N/A'}...")