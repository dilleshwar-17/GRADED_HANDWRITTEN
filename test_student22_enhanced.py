#!/usr/bin/env python
"""Test Student_22 with enhanced Vision AI grading."""

import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engines.vision_ai import VisionAIEngine


def load_hash_to_student():
    with open('evaluation/conditions_manifest.json', 'r', encoding='utf-8') as f:
        manifest = json.load(f)
    return manifest['hash_to_student']


def find_student_pages(student_id, hash_to_student):
    for h, sid in hash_to_student.items():
        if sid != student_id:
            continue
        pages = [f"evaluation/rendered_pages/{h}/page_{i:04d}.png" for i in range(1, 5)]
        if all(os.path.exists(p) for p in pages):
            return pages
        cond = [f"evaluation/images/conditions/{h}/original_page_{i:04d}.png" for i in range(1, 5)]
        if all(os.path.exists(p) for p in cond):
            return cond
    return None


def parse_grading_response(response_text):
    import re
    import json

    results = {}

    json_match = re.search(r'\{.*\}', response_text, re.DOTALL)
    if json_match:
        try:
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

    lines = response_text.split('\n')
    for line in lines:
        line = line.strip()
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


def main():
    print("=" * 60)
    print("TESTING STUDENT_22 WITH ENHANCED VISION AI GRADING")
    print("=" * 60)

    # Load hash to student mapping
    hash_to_student = load_hash_to_student()
    print(f"Hash->student mappings: {len(hash_to_student)}")

    # Initialize Vision AI
    engine = VisionAIEngine()
    if not engine.client:
        print("ERROR: No Vision AI client")
        return
    print(f"Engine: {engine.version}")

    # Load answer key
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
    print(f"Loaded {len(answer_key)} answer key entries")

    # Get Student_22 pages
    student_id = "Student_22"
    pages = find_student_pages(student_id, hash_to_student)
    if not pages:
        print(f"NO PAGES FOUND FOR {student_id}")
        return
    print(f"Found {len(pages)} pages for {student_id}:")
    for p in pages:
        print(f"  {p}")

    # Build enhanced grading prompt with answer key
    ak_summary = ", ".join([f'Q{k}={v["correct"]}' for k, v in answer_key.items() if k.startswith('Q')])

    prompt = f"""Grade this student's answer sheet from all 4 pages. The exam has 35 questions:

EXAM STRUCTURE:
- Q1-Q20: Multiple Choice (1 mark each). Correct answers: {ak_summary}
- Q21-Q35: Short Answer (2 marks each). Use the answer key for reference.

CRITICAL: Only score questions you can actually see. If a short answer is not visible on the pages, mark it "not_present" rather than inventing a score. Return JSON with per-question scores, e.g. {{"Q1": 1, "Q2": 0, "Q3": "not_present", ..., "Q35": 2}}. Be precise — when in doubt, output "not_present"."""

    print(f"\nSending all {len(pages)} pages to Vision AI for grading...")
    print(f"Prompt length: {len(prompt)} characters")

    # Process with grading prompt - send all pages at once
    output = engine.process_images(pages, custom_prompt=prompt)

    if output.error:
        print(f"API ERROR: {output.error}")
        return

    print(f"\nRaw response (first 500 chars):")
    print(output.transcription[:500])
    print("...")

    # Parse grading response
    scores = parse_grading_response(output.transcription)

    print(f"\nParsed scores ({len(scores)}/35 questions):")
    for q in sorted(scores.keys(), key=lambda x: int(x[1:])):
        print(f"  {q}: {scores[q]}")

    # Count statistics
    mcq_count = sum(1 for q in scores if q in [f"Q{i}" for i in range(1, 21)])
    mcq_correct = sum(1 for q, v in scores.items() if q in [f"Q{i}" for i in range(1, 21)] and v == 1.0)
    sa_count = sum(1 for q in scores if q in [f"Q{i}" for i in range(21, 36)])
    sa_not_present = sum(1 for q, v in scores.items() if q in [f"Q{i}" for i in range(21, 36)] and v == "not_present")
    sa_scored = sum(1 for q, v in scores.items() if q in [f"Q{i}" for i in range(21, 36)] and v != "not_present")

    print(f"\nSTATISTICS:")
    print(f"  MCQ: {mcq_correct}/{mcq_count} correct ({mcq_correct/mcq_count*100:.1f}%)")
    print(f"  SA: {sa_scored}/{sa_count} scored, {sa_not_present} not_present")
    print(f"  Confidence: {output.confidence_score}")
    print(f"  Processing time: {output.processing_time_ms}ms")

    # Save result
    result = {
        'student_id': student_id,
        'condition': 'original',
        'image_paths': pages,
        'scores': scores,
        'confidence': output.confidence_score,
        'processing_time': output.processing_time_ms
    }
    with open('evaluation/student_22_enhanced_result.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, indent=2)
    print(f"\nResult saved to evaluation/student_22_enhanced_result.json")


if __name__ == "__main__":
    main()