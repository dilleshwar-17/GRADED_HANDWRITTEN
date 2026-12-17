#!/usr/bin/env python
"""Vision AI Direct Grading for Student_22 specifically."""

import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engines.vision_ai import VisionAIEngine


def load_ground_truth():
    with open('evaluation/ground_truth.json', 'r', encoding='utf-8') as f:
        gt = json.load(f)
    return gt


def load_hash_to_student():
    """Load the validated hash -> student mapping from the conditions manifest."""
    with open('evaluation/conditions_manifest.json', 'r', encoding='utf-8') as f:
        manifest = json.load(f)
    return manifest['hash_to_student']


def find_student_pages(student_id, hash_to_student):
    """Find ALL original condition pages for a student via the manifest mapping.

    The answer booklet is 4 pages: page 1 holds MCQ answers (Q1-Q20) and
    pages 2-4 hold the short answers (Q21-Q35). Direct grading must see
    every page, otherwise the model invents scores for questions it was
    never shown.
    """
    for h, sid in hash_to_student.items():
        if sid != student_id:
            continue
        pages = [f"evaluation/rendered_pages/{h}/page_{i:04d}.png" for i in range(1, 5)]
        if all(os.path.exists(p) for p in pages):
            return pages
        # Fallback to conditions/original if exists
        cond = [f"evaluation/images/conditions/{h}/original_page_{i:04d}.png" for i in range(1, 5)]
        if all(os.path.exists(p) for p in cond):
            return cond
    return None


def parse_grading_response(response_text):
    """
    Parse Vision AI grading response.
    Expected format: JSON with per-question scores or structured text.
    """
    import re

    results = {}

    # Try to find JSON in response
    json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
    if json_match:
        try:
            parsed = json.loads(json_match.group(0))
            if isinstance(parsed, dict):
                for k, v in parsed.items():
                    if k.startswith('Q'):
                        results[k] = float(v) if isinstance(v, (int, float)) else v
                return results
        except Exception:
            pass

    # Fallback: look for patterns like "Q1: 1", "Q1 = 1", "1. 1/1", etc.
    lines = response_text.split('\n')
    for line in lines:
        line = line.strip()
        m = re.match(r'Q?(\d+)[:=\s]+(\d+(?:\.\d+)?)', line, re.IGNORECASE)
        if m:
            q_num = int(m.group(1))
            score = float(m.group(2))
            if 1 <= q_num <= 35:
                results[f"Q{q_num}"] = score

    return results


def main():
    print("=" * 60)
    print("VISION AI DIRECT GRADING FOR STUDENT_22")
    print("=" * 60)

    gt = load_ground_truth()

    # Load the validated hash -> student mapping
    hash_to_student = load_hash_to_student()
    print(f"Hash->student mappings: {len(hash_to_student)}")

    # Initialize Vision AI
    engine = VisionAIEngine()
    if not engine.client:
        print("ERROR: No Vision AI client")
        return
    print(f"Engine: {engine.version}")

    # Load answer key for grading reference
    with open('C:/Users/srira/Downloads/answerkey.txt', 'r') as f:
        answer_key = {}
        for line in f:
            if line.strip() and not line.startswith('Question_Number'):
                parts = line.strip().split(',')
                if len(parts) >= 3:
                    q_num = parts[0]
                    q_type = parts[1]
                    correct = parts[2].strip('"')
                    answer_key[f"Q{q_num}"] = {'type': q_type, 'correct': correct}

    student_id = "Student_22"
    print(f"\nProcessing {student_id}...")

    # Find ALL 4 pages of the student's answer booklet
    pages = find_student_pages(student_id, hash_to_student)
    if not pages:
        print("NO PAGES FOUND")
        return

    print(f"Found {len(pages)} pages:")
    for p in pages:
        print(f"  {p}")

    # Build grading prompt - send all 4 pages so model can see every question
    prompt = f"""Grade this student's answer sheet from all 4 pages. The exam has 35 questions:
- Q1-Q20: Multiple Choice (1 mark each). Correct answers: {', '.join([f'Q{i}={answer_key.get(f"Q{i}", {}).get("correct", "?")}' for i in range(1, 21)])}
- Q21-Q35: Short Answer (2 marks each). Use the answer key for reference.

Important: Only score questions you can actually see. If a short answer is not visible on the pages, mark it "not_present" rather than inventing a score. Return JSON with per-question scores, e.g. {{"Q1": 1, "Q2": 0, "Q3": "not_present", ..., "Q35": 2}}"""

    # Process with grading prompt - send all 4 pages at once
    print("Sending to Vision AI...")
    output = engine.process_images(pages, custom_prompt=prompt)

    if output.error:
        print(f"API ERROR: {output.error}")
        return

    # Parse grading response
    scores = parse_grading_response(output.transcription)

    # Store result
    result = {
        'student_id': student_id,
        'condition': 'original',
        'image_path': pages[0],
        'scores': scores,
        'confidence': output.confidence_score,
        'processing_time': output.processing_time_ms
    }

    seen = sum(1 for s in scores.values() if s not in ('not_present', None, ''))
    print(f"OK - graded {seen}/35 questions (elligible)")
    print(f"Confidence: {output.confidence_score}")
    print(f"Processing time: {output.processing_time_ms}ms")

    # Compare with ground truth
    student_gt = [e for e in gt if e['student_id'] == student_id]
    mcq_gt = {e['question_id']: e for e in student_gt if e['question_type'] == 'MCQ'}
    sa_gt = {e['question_id']: e for e in student_gt if e['question_type'] == 'Short_Answer'}

    print("\n" + "=" * 60)
    print("DETAILED COMPARISON WITH GROUND TRUTH")
    print("=" * 60)

    mcq_correct = 0
    mcq_total = 0
    sa_correct = 0
    sa_total = 0
    sa_not_present = 0

    for q in range(1, 36):
        q_key = f"Q{q}"
        if q_key in scores:
            if q <= 20:  # MCQ
                mcq_total += 1
                gt_entry = mcq_gt.get(q_key, {})
                correct_answer = gt_entry.get('correct_answer', '?')
                teacher_marks = gt_entry.get('teacher_marks', 0)

                predicted = scores[q_key]
                if predicted not in ('not_present', None, ''):
                    if int(predicted) == teacher_marks:
                        mcq_correct += 1
                        status = "✓"
                    else:
                        status = "✗"
                    print(f"  {q_key}: predicted={predicted}, ground_truth={teacher_marks} (correct={correct_answer}) {status}")
                else:
                    print(f"  {q_key}: not_present (ground_truth={teacher_marks})")
            else:  # Short Answer
                sa_total += 1
                gt_entry = sa_gt.get(q_key, {})
                teacher_marks = gt_entry.get('teacher_marks', 0)

                predicted = scores[q_key]
                if predicted not in ('not_present', None, ''):
                    # For short answer, consider it correct if marks match
                    if predicted == teacher_marks:
                        sa_correct += 1
                        status = "✓"
                    else:
                        status = "✗"
                    print(f"  {q_key}: predicted={predicted}, ground_truth={teacher_marks} {status}")
                else:
                    sa_not_present += 1
                    print(f"  {q_key}: not_present (ground_truth={teacher_marks})")
        else:
            print(f"  {q_key}: NOT GRADED")

    print("\n" + "=" * 60)
    print("SUMMARY FOR STUDENT_22")
    print("=" * 60)
    print(f"MCQ Accuracy: {mcq_correct}/{mcq_total} = {mcq_correct/mcq_total*100:.1f}%" if mcq_total > 0 else "MCQ: N/A")
    print(f"Short Answer Scored: {sa_total - sa_not_present}/{sa_total} = {(sa_total - sa_not_present)/sa_total*100:.1f}%" if sa_total > 0 else "SA: N/A")
    print(f"Short Answer Accuracy: {sa_correct}/{sa_total - sa_not_present} = {sa_correct/(sa_total - sa_not_present)*100:.1f}%" if (sa_total - sa_not_present) > 0 else "SA Accuracy: N/A")
    print(f"Confidence: {output.confidence_score}")
    print(f"Processing Time: {output.processing_time_ms}ms")

    # Save result
    with open('evaluation/vision_ai_student22_result.json', 'w', encoding='utf-8') as f:
        json.dump({
            'student_id': student_id,
            'result': result,
            'analysis': {
                'mcq_accuracy': mcq_correct / mcq_total if mcq_total > 0 else 0,
                'sa_coverage': (sa_total - sa_not_present) / sa_total if sa_total > 0 else 0,
                'sa_accuracy': sa_correct / (sa_total - sa_not_present) if (sa_total - sa_not_present) > 0 else 0,
            }
        }, f, indent=2)

    print("\nResults saved to evaluation/vision_ai_student22_result.json")


if __name__ == "__main__":
    main()