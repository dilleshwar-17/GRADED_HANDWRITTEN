#!/usr/bin/env python
"""
Phase 3 Five-Student Pilot - Direct Pipeline Test
Bypasses TestClient file upload issue by directly creating submissions
and running pipeline stages. Tests Tesseract OCR and Vision AI integration.
"""

import os
import sys
import json
import time
import hashlib
from PIL import Image
import tempfile

sys.path.insert(0, r"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten")

from fastapi.testclient import TestClient
from app.main import app
from app.db import init_db, get_db
from app.models import Submission, GradingRun, GradingRunStatus, Examination, Question
from engines.tesseract import TesseractEngine
from engines.vision_ai import VisionAIEngine
from services.grading import GradingService

client = TestClient(app)

print("=" * 70)
print("PHASE 3: FIVE-STUDENT AUTONOMOUS PILOT TEST (Direct Pipeline)")
print("=" * 70)

# Initialize database
print("\n1. Initializing database...")
init_db()
print("   Database ready.")

# Get DB session
db = next(get_db())

# Step 1: Create an examination via normal API intake
print("\n2. Creating examination via normal intake workflow...")
exam_create = {
    "title": "Phase 3 Five Student Pilot",
    "description": "Autonomous evaluation pilot with 5 students",
    "languages": ["en"],
    "max_marks": 50,
    "questions": [
        {"question_number": 1, "text": "Which of the following is an assumption of Linear Regression?", "answer_key": "B", "max_marks": 1, "rubric": "Grade based on correctness"},
        {"question_number": 2, "text": "In a perfectly fitted regression model, the sum of residuals should be:", "answer_key": "Z", "max_marks": 1, "rubric": "Grade based on correctness"},
        {"question_number": 3, "text": "Which distance metric is used for categorical variables of equal length?", "answer_key": "A", "max_marks": 1, "rubric": "Grade based on correctness"},
        {"question_number": 4, "text": "Supervised learning can be split into which two main categories?", "answer_key": "C", "max_marks": 1, "rubric": "Grade based on correctness"},
        {"question_number": 5, "text": "Which ensemble method is based on decision trees?", "answer_key": "B", "max_marks": 1, "rubric": "Grade based on correctness"}
    ]
}

resp = client.post("/api/examinations", json=exam_create)
if resp.status_code != 200:
    print(f"   FAIL: {resp.status_code}: {resp.text}")
    sys.exit(1)

exam = resp.json()
exam_id = exam["id"]
print(f"   Examination: {exam['title']} (ID: {exam_id})")
print(f"   Questions: {len(exam['questions'])}")

# Step 2: Create student submissions directly (bypassing TestClient file upload issue)
print("\n3. Creating student submissions...")

pilot_students = [
    {"id": "Student_13"},
    {"id": "Student_18"},
    {"id": "Student_29"},
    {"id": "Student_03"},
    {"id": "Student_48"},
]

submission_ids = []

for student in pilot_students:
    # Create a simple test image (white background) and SAVE it
    test_img = Image.new('RGB', (800, 1000), color='white')
    
    with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
        test_img.save(tmp.name, format='PNG')
        tmp_path = tmp.name

    # Read image bytes and compute hash
    with open(tmp_path, 'rb') as f:
        file_bytes = f.read()
    
    file_hash = hashlib.sha256(file_bytes).hexdigest()
    file_ext = '.png'
    saved_filename = f"{file_hash}{file_ext}"
    storage_path = os.path.join("storage/originals", saved_filename)
    
    # Save the file
    with open(storage_path, "wb") as f:
        f.write(file_bytes)
    
    # Create submission record directly
    submission = Submission(
        examination_id=exam_id,
        student_id=student["id"],
        file_path=storage_path,
        file_hash=file_hash
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)
    
    submission_ids.append(submission.id)
    print(f"   + {student['id']}: Submission ID {submission.id} (hash: {file_hash[:16]}..., size: {len(file_bytes)} bytes)")
    
    os.unlink(tmp_path)

print(f"\n   Total submissions created: {len(submission_ids)}")

# Step 3: Initialize recognition engines and grading service
print("\n4. Initializing engines...")
tesseract_engine = TesseractEngine()
vision_engine = VisionAIEngine()
grading_service = GradingService()

print(f"   Tesseract version: {tesseract_engine.version}")
print(f"   Vision AI version: {vision_engine.version}")
print(f"   Vision AI client: {vision_engine.client is not None}")

# Step 4: Process each submission through the pipeline
print("\n5. Processing submissions through pipeline stages...")

for sid in submission_ids:
    sub = db.query(Submission).filter(Submission.id == sid).first()
    file_path = sub.file_path
    languages = ["en"]
    
    print(f"\n   Processing student {sub.student_id} (Submission {sid}):")
    
    # Stage: PREPROCESSING - file validation
    if not os.path.exists(file_path):
        print(f"     ERROR: File not found: {file_path}")
        continue
    
    file_size = os.path.getsize(file_path)
    print(f"     File: {os.path.basename(file_path)} ({file_size} bytes)")
    
    # Stage: RECOGNITION - Approach A: Tesseract OCR
    print(f"     Running Tesseract OCR (English)...")
    try:
        tess_result = tesseract_engine.process_image(file_path, languages=["en"])
        print(f"       Transcription: '{tess_result.transcription[:80]}'")
        print(f"       Confidence: {tess_result.confidence_score:.2f}")
        print(f"       Processing time: {tess_result.processing_time_ms}ms")
        print(f"       Model version: {tess_result.model_version}")
        print(f"       Error: {tess_result.error}")
        
        # Create grading run for Approach A
        run_a = GradingRun(
            submission_id=sid,
            run_number=1,
            approach="A_Tesseract",
            status=GradingRunStatus.COMPLETED if not tess_result.error else GradingRunStatus.FAILED,
            transcription=tess_result.transcription,
            confidence_score=tess_result.confidence_score,
            processing_time_ms=tess_result.processing_time_ms,
            model_version=tess_result.model_version,
            error_message=tess_result.error
        )
        db.add(run_a)
        db.commit()
        db.refresh(run_a)
        
        # Grade the transcription (heuristic grading)
        if tess_result.transcription and not tess_result.error:
            first_q = db.query(Question).filter(Question.examination_id == exam_id).first()
            if first_q:
                grade_res = grading_service.grade_transcription(
                    tess_result.transcription,
                    first_q.text,
                    first_q.answer_key,
                    first_q.max_marks,
                    first_q.rubric
                )
                run_a.marks = min(grade_res["marks"], first_q.max_marks)
                run_a.explanation = grade_res["explanation"]
                db.commit()
                print(f"       Grading: marks={run_a.marks}/{first_q.max_marks}")
        else:
            run_a.marks = 0.0
            run_a.explanation = "No transcription available for grading"
            db.commit()
            
    except Exception as e:
        print(f"       Tesseract error: {type(e).__name__}: {str(e)[:100]}")
        run_a = GradingRun(
            submission_id=sid,
            run_number=1,
            approach="A_Tesseract",
            status=GradingRunStatus.FAILED,
            error_message=str(e)
        )
        db.add(run_a)
        db.commit()
    
    # Stage: RECOGNITION - Approach C: Vision AI Transcription
    print(f"     Running Vision AI Transcription...")
    try:
        vision_result = vision_engine.process_image(file_path)
        print(f"       Transcription: '{vision_result.transcription[:80]}'")
        print(f"       Confidence: {vision_result.confidence_score:.2f}")
        print(f"       Processing time: {vision_result.processing_time_ms}ms")
        print(f"       Model version: {vision_result.model_version}")
        print(f"       Error: {vision_result.error}")
        
        # Create grading run for Approach C
        run_c = GradingRun(
            submission_id=sid,
            run_number=2,
            approach="C_VisionAI_Transcription",
            status=GradingRunStatus.COMPLETED if not vision_result.error else GradingRunStatus.FAILED,
            transcription=vision_result.transcription,
            confidence_score=vision_result.confidence_score,
            processing_time_ms=vision_result.processing_time_ms,
            model_version=vision_result.model_version,
            error_message=vision_result.error
        )
        db.add(run_c)
        db.commit()
        db.refresh(run_c)
        
        # Grade the transcription
        if vision_result.transcription and not vision_result.error:
            first_q = db.query(Question).filter(Question.examination_id == exam_id).first()
            if first_q:
                grade_res = grading_service.grade_transcription(
                    vision_result.transcription,
                    first_q.text,
                    first_q.answer_key,
                    first_q.max_marks,
                    first_q.rubric
                )
                run_c.marks = min(grade_res["marks"], first_q.max_marks)
                run_c.explanation = grade_res["explanation"]
                db.commit()
                print(f"       Grading: marks={run_c.marks}/{first_q.max_marks}")
        else:
            run_c.marks = 0.0
            run_c.explanation = "No transcription available for grading"
            db.commit()
            
    except Exception as e:
        print(f"       Vision AI error: {type(e).__name__}: {str(e)[:100]}")
        run_c = GradingRun(
            submission_id=sid,
            run_number=2,
            approach="C_VisionAI_Transcription",
            status=GradingRunStatus.FAILED,
            error_message=str(e)
        )
        db.add(run_c)
        db.commit()
    
    # Stage: GRADING - Approach D: Direct-Image Grading
    print(f"     Running Direct-Image Grading (Method D)...")
    try:
        # Direct image grading sends the image to Vision AI without OCR
        if vision_engine.client:
            mime_type, base64_image = vision_engine._encode_image(file_path)
            
            from openai import OpenAI
            import json as json_mod
            
            first_q = db.query(Question).filter(Question.examination_id == exam_id).first()
            if first_q:
                prompt = f"""You are grading a student's handwritten answer.
Question: {first_q.text}
Correct Answer Key: {first_q.answer_key}
Maximum Marks: {first_q.max_marks}
Return JSON: {{"marks": <float>, "explanation": "<string>"}}

Student Answer Image: [attached]"""

                response = vision_engine.client.chat.completions.create(
                    model=vision_engine.version,
                    messages=[
                        {"role": "system", "content": "You are a fair and rigorous teacher grading handwritten student answers."},
                        {"role": "user", "content": [
                            {"type": "text", "text": prompt},
                            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_image}"}}
                        ]}
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.0
                )
                
                grade_result = json_mod.loads(response.choices[0].message.content or "{}")
                marks = float(grade_result.get("marks", 0.0))
                explanation = grade_result.get("explanation", "")
                
                if marks > first_q.max_marks:
                    marks = float(first_q.max_marks)
                
                print(f"       Direct grading: marks={marks}/{first_q.max_marks}")
                print(f"       Explanation: {explanation[:100]}")
                
                run_d = GradingRun(
                    submission_id=sid,
                    run_number=3,
                    approach="D_DirectImage_VisionAI",
                    status=GradingRunStatus.COMPLETED,
                    transcription="",
                    marks=marks,
                    explanation=explanation,
                    model_version=vision_engine.version,
                    error_message=None
                )
                db.add(run_d)
                db.commit()
                print(f"       Grading run D saved with marks={marks}")
            else:
                print(f"       Skipped: Vision AI client not available")
        else:
            print(f"       Skipped: Vision AI client not available (no valid API key)")
            
    except Exception as e:
        print(f"       Direct-image grading error: {type(e).__name__}: {str(e)[:100]}")
        run_d = GradingRun(
            submission_id=sid,
            run_number=3,
            approach="D_DirectImage_VisionAI",
            status=GradingRunStatus.FAILED,
            error_message=str(e)
        )
        db.add(run_d)
        db.commit()

print("\n" + "=" * 70)
print("PILOT TEST RESULTS")
print("=" * 70)

# Query all grading runs for summary
for sid in submission_ids:
    sub = db.query(Submission).filter(Submission.id == sid).first()
    runs = db.query(GradingRun).filter(GradingRun.submission_id == sid).all()
    
    print(f"\n   {sub.student_id} (Submission {sid}):")
    for run in runs:
        status_str = run.status.value if hasattr(run.status, 'value') else str(run.status)
        marks_str = f"{run.marks}" if run.marks is not None else "N/A"
        print(f"     {run.approach}: status={status_str}, marks={marks_str}, error={run.error_message[:60] if run.error_message else None}")

db.close()

# Save results
results = {
    "examination_id": exam_id,
    "examination_title": exam["title"],
    "students_tested": len(submission_ids),
    "pilot_students": [s["id"] for s in pilot_students],
    "tesseract_version": tesseract_engine.version,
    "vision_ai_version": vision_engine.version,
    "vision_ai_client_available": vision_engine.client is not None,
    "constraints": {
        "poppler_missing": True,
        "openai_api_key_placeholder": True,
    },
    "timestamp": time.time()
}

with open("evaluation/pilot_phase3_results.json", "w") as f:
    json.dump(results, f, indent=2)

print(f"\nPilot results saved to evaluation/pilot_phase3_results.json")
print("\n" + "=" * 70)
print("PHASE 3 PILOT TEST COMPLETE")
print("=" * 70)