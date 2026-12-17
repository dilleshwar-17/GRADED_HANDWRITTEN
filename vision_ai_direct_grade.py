#!/usr/bin/env python
"""Phase 10-11: Vision AI Direct Image Grading (Approach D) — Enhanced with Keyword-based SA Scoring.

Grades student answer sheets directly from images without transcription.
Uses Vision AI with keyword-based grading prompt for short answers.
Tests on 10 students for demo evaluation.
"""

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

    # Count MCQ entries
    mcq_entries = [e for e in gt if e['question_type'] == 'MCQ']
    print(f"Total MCQ entries: {len(mcq_entries)}")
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
    Expected format: JSON with per-question scores including "not_present".
    Handles: {"Q1": 1, "Q2": "not_present", ...}, also fallback patterns.
    """
    import re
    import json

    results = {}

    # Try to find complete JSON object in response
    json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
    if json_match:
        try:
            # Find the outermost JSON - try to parse the full match
            potential_json = json_match.group(0)
            parsed = json.loads(potential_json)
            if isinstance(parsed, dict):
                for k, v in parsed.items():
                    if k.startswith('Q') and 1 <= int(k[1:]) <= 35:
                        if v == "not_present" or v == "not present":
                            results[k] = "not_present"
                        elif isinstance(v, (int, float)):
                            results[k] = float(v)
                        elif isinstance(v, str):
                            results[k] = v
                if results:
                    return results
        except Exception:
            pass

    # Fallback: look for patterns like "Q1: 1", "Q1 = 1", etc.
    lines = response_text.split('\n')
    for line in lines:
        line = line.strip()
        # Pattern: "Q1: 1" or "Q1 = 1" or "Q1: not_present"
        m = re.match(r'Q?(\d+)[:=\s]+(\s*"?not_present"?\s*|[\d.]+)', line, re.IGNORECASE)
        if m:
            q_num = int(m.group(1))
            score_str = m.group(2).strip().strip('"')
            if 1 <= q_num <= 35:
                if score_str.lower() == "not_present":
                    results[f"Q{q_num}"] = "not_present"
                else:
                    try:
                        score = float(score_str)
                        results[f"Q{q_num}"] = score
                    except ValueError:
                        pass

    return results


def load_answer_key():
    """Load full answer key including short answer keywords."""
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
    return answer_key


def main():
    print("=" * 60)
    print("PHASE 10-11: VISION AI DIRECT IMAGE GRADING (Approach D)")
    print("ENHANCED: Keyword-based Short Answer Scoring")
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

    # Get first 10 students for demo
    students_needed = sorted(set(e['student_id'] for e in gt if e['question_type'] == 'MCQ'))
    MAX_STUDENTS = 10
    students_needed = students_needed[:MAX_STUDENTS]
    print(f"Students for direct grading: {len(students_needed)}")

    # Load FULL answer key (MCQ + SA with keywords)
    answer_key = load_answer_key()
    print(f"Answer key loaded: {len(answer_key)} questions")

    results = []
    failed_students = []

    for i, student_id in enumerate(students_needed, 1):
        print(f"\n[{i}/{len(students_needed)}] {student_id}...", end=' ')

        # Find ALL 4 pages of the student's answer booklet
        pages = find_student_pages(student_id, hash_to_student)
        if not pages:
            print("NO PAGES")
            failed_students.append((student_id, "no_pages"))
            continue

        # Use enhanced keyword-based grading method
        output = engine.grade_all_pages_with_keywords(pages, answer_key)

        if output.get("error"):
            print(f"API ERROR: {output['error']}")
            failed_students.append((student_id, output['error']))
            continue

        scores = output.get("scores", {})
        confidence = output.get("confidence", 0.0)
        processing_time = output.get("processing_time_ms", 0)

        # Store result
        results.append({
            'student_id': student_id,
            'condition': 'original',
            'image_path': pages[0],
            'scores': scores,
            'confidence': confidence,
            'processing_time': processing_time
        })

        seen = sum(1 for s in scores.values() if s not in ('not_present', None, ''))
        mcq_graded = sum(1 for k, v in scores.items() if int(k[1:]) <= 20 and v != "not_present")
        sa_graded = sum(1 for k, v in scores.items() if int(k[1:]) >= 21 and v != "not_present")
        print(f"OK - graded {seen}/35 questions (MCQ: {mcq_graded}/20, SA: {sa_graded}/15)")

        time.sleep(0.5)  # Rate limiting

    # Save results
    with open('evaluation/vision_ai_direct_grade_results.json', 'w', encoding='utf-8') as f:
        json.dump({
            'students_processed': len(results),
            'failed_students': failed_students,
            'results': results
        }, f, indent=2)

    print("\n" + "=" * 60)
    print("DIRECT GRADING COMPLETE (Enhanced Keyword-Based)")
    print("=" * 60)
    print(f"Students processed: {len(results)}")
    print(f"Failed: {len(failed_students)}")

    # Summary stats
    if results:
        total_mcq = sum(sum(1 for k, v in r['scores'].items() if int(k[1:]) <= 20 and v != "not_present") for r in results)
        total_sa = sum(sum(1 for k, v in r['scores'].items() if int(k[1:]) >= 21 and v != "not_present") for r in results)
        total_questions = sum(len([v for v in r['scores'].values() if v != "not_present"]) for r in results)
        print(f"Total MCQ graded: {total_mcq}/200")
        print(f"Total SA graded: {total_sa}/150")
        print(f"Total questions graded: {total_questions}/350")


if __name__ == "__main__":
    main()