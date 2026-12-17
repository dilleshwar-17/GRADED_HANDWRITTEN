#!/usr/bin/env python
"""Phase 9: Vision AI batch transcription of 50 student pages to populate 750 short-answer entries.

Transcribes each student's page once, extracts Q21-Q35 content, updates ground_truth.json.
"""

import json
import os
import sys
import time
from pathlib import Path
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engines.vision_ai import VisionAIEngine


def load_ground_truth():
    with open('evaluation/ground_truth.json', 'r', encoding='utf-8') as f:
        gt = json.load(f)

    # Count pending
    pending = [e for e in gt if e['question_type'] == 'Short_Answer' and e['ground_truth_source'] == 'pending_transcription']
    print(f"Total entries: {len(gt)} | Pending short-answer: {len(pending)}")
    return gt, pending


def load_hash_to_student():
    """Load the validated hash -> student mapping from the conditions manifest."""
    with open('evaluation/conditions_manifest.json', 'r', encoding='utf-8') as f:
        manifest = json.load(f)
    return manifest['hash_to_student']


def find_student_pages(student_id, hash_to_student):
    """Find ALL rendered pages for a student via the manifest mapping.

    Page 1 holds MCQ answers (Q1-Q20); short answers (Q21-Q35) live on
    pages 2-4, so we return every existing page and transcribe all of them.
    """
    for h, sid in hash_to_student.items():
        if sid != student_id:
            continue
        # Collect all pages that exist in rendered_pages
        rend_dir = f"evaluation/rendered_pages/{h}"
        pages = sorted(
            os.path.join(rend_dir, f)
            for f in os.listdir(rend_dir)
            if f.startswith("page_") and f.endswith(".png")
        ) if os.path.isdir(rend_dir) else []
        if pages:
            return pages
        # Fallback: single original page in conditions/original
        cond_path = f"evaluation/images/conditions/{h}/original_page_0001.png"
        if os.path.exists(cond_path):
            return [cond_path]
    return []


SHORT_ANSWER_PROMPT = (
    "Transcribe all handwritten text on this exam page accurately.\n"
    "This page contains answers to short-answer questions (numbered Q21 to Q35).\n"
    "Format each answer as:\n"
    "Q<number>: <full answer text>\n"
    "Include all lines of text belonging to each question. If multiple lines belong "
    "to the same question, combine them into one paragraph. If a question is not "
    "answered on this page, do not write anything for it."
)


def parse_transcription_for_short_answers(full_text, question_key="Short_Answer"):
    """
    Parse Vision AI transcription to extract Q21-Q35 content.

    The prompt asks Vision AI to output "Q<number>: <answer>" lines. We match
    that format plus a tolerant fallback for bare "21. text" lines. Text may
    span multiple lines before the next Q marker, so we accumulate until the
    next numbered marker.
    """
    import re

    short_answers = {}

    # Split on question markers: "Q21:" or "21." or "21:" at line start.
    # Accumulate continuation lines into the current question.
    pattern = re.compile(r'^(?:Q\s*)?(\d{1,2})\s*[:\.]\s*(.*)$')

    current_q = None
    buffer = []

    def flush():
        if current_q is not None and 21 <= current_q <= 35:
            text = ' '.join(part.strip() for part in buffer if part.strip())
            text = re.sub(r'\s+', ' ', text).strip()
            if text:
                short_answers[f"Q{current_q}"] = text

    for raw in full_text.split('\n'):
        line = raw.strip()
        if not line:
            continue
        m = pattern.match(line)
        if m:
            # New question marker: flush previous
            flush()
            q_num = int(m.group(1))
            current_q = q_num
            buffer = [m.group(2)]
        else:
            # Continuation of current question
            if current_q is not None:
                buffer.append(line)
    flush()

    return short_answers


def main():
    print("=" * 60)
    print("PHASE 9: VISION AI BATCH SHORT-ANSWER TRANSCRIPTION")
    print("=" * 60)

    gt, pending = load_ground_truth()

    if not pending:
        print("All short-answers already transcribed!")
        return

    # Load the validated hash -> student mapping
    hash_to_student = load_hash_to_student()
    print(f"Hash->student mappings: {len(hash_to_student)}")

    # Initialize Vision AI
    engine = VisionAIEngine()
    if not engine.client:
        print("ERROR: No Vision AI client")
        return
    print(f"Engine: {engine.version}")

    # Group pending by student
    students_needed = sorted(set(e['student_id'] for e in pending))

    # Limit to 10 students for cost control (demo evaluation subset)
    MAX_STUDENTS = 10
    if len(students_needed) > MAX_STUDENTS:
        students_needed = students_needed[:MAX_STUDENTS]
        print(f"Cost control: limiting to first {MAX_STUDENTS} students")

    print(f"Students needing transcription: {len(students_needed)}")

    transcribed_count = 0
    failed_students = []
    api_calls = 0

    for i, student_id in enumerate(students_needed, 1):
        print(f"\n[{i}/{len(students_needed)}] {student_id}...", end=' ')

        # Find all page images (page 1 = MCQ only; pages 2-4 = short answers)
        image_paths = find_student_pages(student_id, hash_to_student)
        if not image_paths:
            print("NO IMAGE")
            failed_students.append((student_id, "no_image"))
            continue

        # Transcribe each page and merge Q21-Q35 answers
        all_short_answers = {}
        combined_texts = []
        page_errors = []
        for page_path in image_paths:
            output = engine.process_image(page_path, custom_prompt=SHORT_ANSWER_PROMPT)
            api_calls += 1
            if output.error:
                page_errors.append((os.path.basename(page_path), output.error))
                continue
            combined_texts.append(f"=== {os.path.basename(page_path)} ===\n{output.transcription}")
            parsed = parse_transcription_for_short_answers(output.transcription)
            for qid, text in parsed.items():
                all_short_answers[qid] = text  # later pages overwrite if duplicated

        if page_errors and not all_short_answers:
            print(f"API ERROR(S): {page_errors[0][1]}")
            failed_students.append((student_id, page_errors[0][1]))
            continue

        # Save the raw combined transcription for this student (audit trail)
        os.makedirs('evaluation/vision_transcriptions', exist_ok=True)
        with open(f'evaluation/vision_transcriptions/{student_id}.txt', 'w', encoding='utf-8') as f:
            f.write('\n\n'.join(combined_texts))

        # Update ground truth
        updated = 0
        for entry in gt:
            if entry['student_id'] == student_id and entry['question_type'] == 'Short_Answer' and entry['ground_truth_source'] == 'pending_transcription':
                qid = entry['question_id']
                if qid in all_short_answers:
                    entry['human_transcription'] = all_short_answers[qid]
                    entry['ground_truth_source'] = 'vision_ai'
                    updated += 1
                else:
                    # Keep as pending if not found in transcription
                    pass

        transcribed_count += updated
        print(f"OK - updated {updated}/15 short answers ({len(page_errors)} page errors)")

        # Save progress every 5 students
        if i % 5 == 0:
            with open('evaluation/ground_truth.json', 'w', encoding='utf-8') as f:
                json.dump(gt, f, indent=2, ensure_ascii=False)
            print(f"  ... progress saved ({transcribed_count} total)")

        time.sleep(0.5)  # Rate limiting

    # Final save
    with open('evaluation/ground_truth.json', 'w', encoding='utf-8') as f:
        json.dump(gt, f, indent=2, ensure_ascii=False)

    print("\n" + "=" * 60)
    print("BATCH TRANSCRIPTION COMPLETE")
    print("=" * 60)
    print(f"Students processed: {len(students_needed)}")
    print(f"Short answers updated: {transcribed_count}/750")
    print(f"Vision API calls: {api_calls}")
    print(f"Failed students: {len(failed_students)}")
    if failed_students:
        for s, e in failed_students:
            print(f"  {s}: {e}")

    # Save results
    with open('evaluation/vision_ai_batch_results.json', 'w', encoding='utf-8') as f:
        json.dump({
            'students_processed': len(students_needed),
            'short_answers_updated': transcribed_count,
            'vision_api_calls': api_calls,
            'failed_students': failed_students
        }, f, indent=2)


if __name__ == "__main__":
    main()
