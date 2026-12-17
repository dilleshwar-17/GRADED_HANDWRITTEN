#!/usr/bin/env python
"""Create the examination from the user's Question.pdf + answerkey.txt."""

import csv

import httpx

BASE = "http://127.0.0.1:8765"
QUESTION_PAPER = r"C:\Users\srira\Downloads\Question.pdf"
ANSWER_KEY = r"C:\Users\srira\Downloads\answerkey.txt"

# Parse the answer key (same format as the dataset key)
questions = []
with open(ANSWER_KEY, newline="", encoding="utf-8") as f:
    reader = csv.reader(f)
    next(reader, None)
    for row in reader:
        if len(row) < 3:
            continue
        number = int(row[0])
        qtype = row[1].strip()
        answer = row[2].strip().strip('"')
        max_marks = 1 if qtype.upper() == "MCQ" else 2
        questions.append({
            "question_number": number,
            "text": f"Question {number} ({qtype})",
            "answer_key": answer,
            "max_marks": max_marks,
            "rubric": "Grade strictly against the answer key.",
        })

print(f"Parsed {len(questions)} questions from {ANSWER_KEY}")

payload = {
    "title": "Data Science Midterm",
    "description": "Data Science",
    "languages": ["eng"],
    "max_marks": sum(q["max_marks"] for q in questions),
    "questions": questions,
}

resp = httpx.post(f"{BASE}/api/examinations", json=payload, timeout=60)
print(f"HTTP {resp.status_code}")
exam = resp.json()
print(f"Examination ID : {exam['id']}")
print(f"Title          : {exam['title']}")
print(f"Questions      : {len(exam['questions'])}")
print(f"Max marks      : {exam['max_marks']}")

# Keep a copy of the question paper alongside the examination metadata
import shutil
from pathlib import Path
dest = Path("data") / "question_papers"
dest.mkdir(parents=True, exist_ok=True)
shutil.copy(QUESTION_PAPER, dest / f"exam_{exam['id']}_Question.pdf")
print(f"Question paper stored: {dest / f'exam_{exam['id']}_Question.pdf'}")

with open("evaluation/current_exam_id.txt", "w") as f:
    f.write(str(exam["id"]))
print(f"\nCurrent examination id saved: {exam['id']}")
