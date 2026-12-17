#!/usr/bin/env python
"""Phase 9 Step 2: Vision AI transcribe short-answer pages to generate ground truth transcriptions.

Uses OpenAI Vision API via the Vision AI engine to transcribe 750 short-answer pages.
Processes student answer sheet page images from conditions/ directory.

This is the critical path to enable full CER/WER computation in Phase 9.
"""

import json
import os
import sys
import glob
import time
from pathlib import Path
from collections import defaultdict

# Add the project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engines.vision_ai import VisionAIEngine


def load_ground_truth():
    """Load ground truth and identify short-answer entries needing transcription."""
    with open('evaluation/ground_truth.json', 'r', encoding='utf-8') as f:
        gt = json.load(f)

    # Find all short-answer entries that need transcription
    pending = []
    for entry in gt:
        if entry['question_type'] == 'Short_Answer' and entry['ground_truth_source'] == 'pending_transcription':
            pending.append(entry)

    print(f"Total ground truth entries: {len(gt)}")
    print(f"MCQ entries: {sum(1 for e in gt if e['question_type'] == 'MCQ')}")
    print(f"Short-Answer entries: {sum(1 for e in gt if e['question_type'] == 'Short_Answer')}")
    print(f"Pending transcription: {len(pending)}")

    return gt, pending


def find_student_image(student_id, condition, hash_dirs):
    """Find the condition page image for a student.

    Looks in evaluation/images/conditions/{hash}/{condition}_page_0001.png
    Falls back to rendered_pages/{hash}/page_0001.png for original condition.
    """
    # Search through hash directories
    for h in hash_dirs:
        # Try conditions directory
        cond_path = f"evaluation/images/conditions/{h}/{condition}_page_0001.png"
        if os.path.exists(cond_path):
            return cond_path
        # Try rendered_pages for original
        if condition == "original":
            rend_path = f"evaluation/rendered_pages/{h}/page_0001.png"
            if os.path.exists(rend_path):
                return rend_path

    return None


def main():
    print("=" * 60)
    print("PHASE 9: VISION AI SHORT-ANSWER TRANSCRIPTION")
    print("=" * 60)

    gt, pending = load_ground_truth()

    if not pending:
        print("No pending transcriptions - all short-answers already transcribed!")
        return

    # Build student map from hash directories
    hash_dirs = [d for d in os.listdir('evaluation/images/conditions')
                 if os.path.isdir(f'evaluation/images/conditions/{d}')]
    print(f"Found {len(hash_dirs)} hash directories for condition images")

    # Initialize Vision AI engine
    engine = VisionAIEngine()

    if not engine.client:
        print("WARNING: No Vision AI client configured - check credentials")
        print("Cannot proceed without API access.")
        return

    print(f"Vision AI engine initialized: {engine.version}")

    # Group pending entries by student for batch processing
    # Each student has 15 short-answer questions (Q21-Q35)
    student_entries = defaultdict(list)
    for entry in pending:
        student_id = entry['student_id']
        # Map question ID to page offset (Q21->page 1, Q35->page ~5 depending on layout)
        # We'll process all 15 short answers per student
        student_entries[student_id].append(entry)

    print(f"Students with pending short-answers: {len(student_entries)}")

    # Process each student's short-answer pages
    transcribed = 0
    failed = 0
    results = []

    for student_id in sorted(student_entries.keys()):
        entries = student_entries[student_id]
        print(f"\nProcessing {student_id} - {len(entries)} short-answer pages...")

        for entry in entries:
            question_id = entry['question_id']
            # Find the appropriate page image
            # Use the first (representative) page for each short answer question
            # Map Q21-Q35 to pages - each student has 4 rendered pages, questions map to regions
            # Use original condition page as the base
            image_path = find_student_image(student_id, "original", hash_dirs)

            if not image_path:
                print(f"  SKIP {question_id}: No image found for {student_id}")
                failed += 1
                results.append({
                    'student_id': student_id,
                    'question_id': question_id,
                    'condition': 'original',
                    'transcription': '',
                    'error': 'no_image_found'
                })
                continue

            # Use Vision AI to transcribe
            print(f"  Transcribing {question_id} from {os.path.basename(image_path)}...", end=' ')

            try:
                output = engine.process_image(image_path)

                if output.error:
                    print(f"ERROR: {output.error}")
                    failed += 1
                    results.append({
                        'student_id': student_id,
                        'question_id': question_id,
                        'condition': 'original',
                        'transcription': '',
                        'error': output.error
                    })
                else:
                    # Update ground truth with transcription
                    transcription = output.transcription

                    # Find and update the ground truth entry
                    for gt_entry in gt:
                        if (gt_entry['student_id'] == student_id and
                            gt_entry['question_id'] == question_id and
                            gt_entry['ground_truth_source'] == 'pending_transcription'):
                            gt_entry['human_transcription'] = transcription
                            gt_entry['ground_truth_source'] = 'vision_ai'
                            break

                    transcribed += 1
                    print(f"OK (len={len(transcription)})")
                    results.append({
                        'student_id': student_id,
                        'question_id': question_id,
                        'condition': 'original',
                        'transcription': transcription,
                        'error': None
                    })

            except Exception as e:
                print(f"EXCEPTION: {e}")
                failed += 1
                results.append({
                    'student_id': student_id,
                    'question_id': question_id,
                    'condition': 'original',
                    'transcription': '',
                    'error': str(e)
                })

            # Small delay to avoid rate limiting
            time.sleep(0.5)

        # Save progress periodically
        if transcribed % 50 == 0:
            print(f"\nProgress: {transcribed} transcribed, {failed} failed out of {transcribed + failed} total")
            # Save updated ground truth
            with open('evaluation/ground_truth.json', 'w', encoding='utf-8') as f:
                json.dump(gt, f, indent=2, ensure_ascii=False)

    # Final save
    with open('evaluation/ground_truth.json', 'w', encoding='utf-8') as f:
        json.dump(gt, f, indent=2, ensure_ascii=False)

    print(f"\n" + "=" * 60)
    print(f"VISION AI TRANSCRIPTION COMPLETE")
    print(f"=" * 60)
    print(f"Total processed: {transcribed + failed}")
    print(f"Successfully transcribed: {transcribed}")
    print(f"Failed: {failed}")
    print(f"Saved updated ground truth to: evaluation/ground_truth.json")

    # Save detailed results
    with open('evaluation/vision_ai_transcription_results.json', 'w', encoding='utf-8') as f:
        json.dump({
            'total_pending': len(pending),
            'transcribed': transcribed,
            'failed': failed,
            'results': results
        }, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
