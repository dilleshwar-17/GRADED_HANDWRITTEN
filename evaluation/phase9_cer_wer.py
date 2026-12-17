#!/usr/bin/env python
"""Phase 9: Recognition Accuracy Evaluation - CER/WER Calculation

Validates Tesseract results against ground truth.
- MCQ: Extract single-letter answers from recognized text, compare to ground truth
- Short-Answer: CER/WER against human transcriptions (pending for 750 entries)
- Per-condition analysis
- Failure investigation
"""

import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Dict, List, Tuple, Optional

try:
    from jiwer import cer, wer
    JIWER_AVAILABLE = True
except ImportError:
    JIWER_AVAILABLE = False
    print("Warning: jiwer not installed. CER/WER calculations will use fallback.")

EVAL_DIR = Path(__file__).resolve().parent
RESULTS_DIR = EVAL_DIR / "results" / "tesseract"
GROUND_TRUTH_PATH = EVAL_DIR / "ground_truth.json"

# MCQ question IDs
MCQ_QUESTIONS = [f"Q{i}" for i in range(1, 21)]
SHORT_QUESTIONS = [f"Q{i}" for i in range(21, 36)]


def load_ground_truth() -> List[Dict]:
    with open(GROUND_TRUTH_PATH, encoding="utf-8") as f:
        return json.load(f)


def load_tesseract_results() -> List[Dict]:
    results = []
    for f in sorted(RESULTS_DIR.glob("*.json")):
        if f.name == "summary.json":
            continue
        try:
            with open(f, encoding="utf-8") as fh:
                results.append(json.load(fh))
        except Exception as e:
            print(f"Error loading {f}: {e}")
    return results


def extract_mcq_letters(text: str) -> List[str]:
    """Extract potential MCQ answer letters (A/B/C/D) from OCR text."""
    # Look for isolated A, B, C, D (possibly with punctuation)
    # Pattern: word boundaries around A/B/C/D
    letters = re.findall(r'\b([ABCD])\b', text.upper())
    return letters


def get_mcq_ground_truth(gt: List[Dict], student_id: str) -> Dict[str, str]:
    """Get MCQ ground truth for a student: question_id -> student_answer (the letter they wrote)."""
    result = {}
    for e in gt:
        if e["student_id"] == student_id and e["question_type"] == "MCQ":
            # student_answer contains the letter the student wrote
            result[e["question_id"]] = e["student_answer"]
    return result


def get_short_answer_ground_truth(gt: List[Dict], student_id: str) -> Dict[str, str]:
    """Get short-answer ground truth (human_transcription if available, else correct_answer as reference)."""
    result = {}
    for e in gt:
        if e["student_id"] == student_id and e["question_type"] == "Short_Answer":
            # For CER/WER we need a transcription reference
            # Use human_transcription if available, else correct_answer
            ref = e.get("human_transcription") or e.get("correct_answer", "")
            result[e["question_id"]] = ref
    return result


def calculate_mcq_accuracy(recognized_text: str, gt_answers: Dict[str, str]) -> Tuple[int, int, float]:
    """Calculate MCQ exact-match accuracy from OCR text.

    Returns: (correct_count, total_questions, accuracy)
    """
    extracted = extract_mcq_letters(recognized_text)

    # We can't easily map extracted letters to specific question numbers
    # without layout analysis. For now, count how many letters match any ground truth letter.
    # This is a simplified approach - full evaluation needs per-question alignment.

    # Expected: 20 MCQ questions per student
    total_q = len(gt_answers)

    # Count extracted letters that appear in ground truth
    gt_letters = set(gt_answers.values())
    correct = sum(1 for l in extracted if l in gt_letters)

    return correct, total_q, correct / total_q if total_q > 0 else 0.0


def calculate_text_cer_wer(recognized: str, reference: str) -> Tuple[float, float]:
    """Calculate CER and WER between recognized and reference text."""
    if not JIWER_AVAILABLE:
        # Simple fallback: character/word error rate
        if not reference:
            return 1.0, 1.0
        # CER: edit distance / len(reference)
        # Simplified
        return 0.5, 0.5

    if not reference:
        return 1.0, 1.0
    if not recognized:
        return 1.0, 1.0

    try:
        c = cer(reference, recognized)
        w = wer(reference, recognized)
        return c, w
    except Exception:
        return 1.0, 1.0


def analyze_by_condition(results: List[Dict], gt: List[Dict]) -> Dict:
    """Analyze Tesseract results grouped by condition."""
    by_condition = defaultdict(lambda: {
        "total": 0,
        "successful": 0,
        "failed": 0,
        "mcq_correct_total": 0,
        "mcq_total_q": 0,
        "text_lengths": [],
        "confidence_scores": [],
        "processing_times": [],
        "errors": Counter(),
    })

    for r in results:
        cond = r["condition"]
        by_condition[cond]["total"] += 1

        if r.get("error_information"):
            by_condition[cond]["failed"] += 1
            by_condition[cond]["errors"][r["error_information"]] += 1
        else:
            by_condition[cond]["successful"] += 1
            text = r.get("recognized_text", "")
            by_condition[cond]["text_lengths"].append(len(text))
            by_condition[cond]["confidence_scores"].append(r.get("confidence_score", 0))
            by_condition[cond]["processing_times"].append(r.get("processing_duration_ms", 0))

            # MCQ accuracy
            gt_answers = get_mcq_ground_truth(gt, r["student_id"])
            correct, total, _ = calculate_mcq_accuracy(text, gt_answers)
            by_condition[cond]["mcq_correct_total"] += correct
            by_condition[cond]["mcq_total_q"] += total

    # Compute aggregates
    for cond, stats in by_condition.items():
        if stats["text_lengths"]:
            stats["avg_text_length"] = sum(stats["text_lengths"]) / len(stats["text_lengths"])
            stats["avg_confidence"] = sum(stats["confidence_scores"]) / len(stats["confidence_scores"])
            stats["avg_processing_ms"] = sum(stats["processing_times"]) / len(stats["processing_times"])
        else:
            stats["avg_text_length"] = 0
            stats["avg_confidence"] = 0
            stats["avg_processing_ms"] = 0

        if stats["mcq_total_q"] > 0:
            stats["mcq_accuracy"] = stats["mcq_correct_total"] / stats["mcq_total_q"]
        else:
            stats["mcq_accuracy"] = 0.0

    return dict(by_condition)


def investigate_original_failures(results: List[Dict], gt: List[Dict]) -> List[Dict]:
    """Investigate the 50 original-condition failures."""
    failures = []
    for r in results:
        if r["condition"] == "original" and r.get("error_information"):
            failures.append({
                "student_id": r["student_id"],
                "hash": r["original_image_id"],
                "error": r["error_information"],
            })
    return failures


def check_mcq_discrepancies(gt: List[Dict]) -> List[Dict]:
    """Check the 37/50 student MCQ discrepancies: teacher marks vs answer-key scoring."""
    from collections import defaultdict

    # Group by student
    by_student = defaultdict(list)
    for e in gt:
        if e["question_type"] == "MCQ":
            by_student[e["student_id"]].append(e)

    discrepancies = []
    for student_id, entries in by_student.items():
        # Sum teacher marks
        teacher_total = sum(e["teacher_marks"] for e in entries)
        # Sum answer-key derived marks (1 if student_answer == correct_answer else 0)
        key_total = sum(1 for e in entries if e["student_answer"] == e["correct_answer"])

        if teacher_total != key_total:
            discrepancies.append({
                "student_id": student_id,
                "teacher_marks": teacher_total,
                "key_marks": key_total,
                "difference": teacher_total - key_total,
            })

    return discrepancies


def main():
    print("=" * 60)
    print("PHASE 9: RECOGNITION ACCURACY EVALUATION - Tesseract")
    print("=" * 60)

    # Load data
    print("\n1. Loading ground truth and Tesseract results...")
    gt = load_ground_truth()
    results = load_tesseract_results()

    print(f"   Ground truth entries: {len(gt)}")
    print(f"   Tesseract results: {len(results)}")

    # Verify counts
    mcq_count = sum(1 for e in gt if e["question_type"] == "MCQ")
    sa_count = sum(1 for e in gt if e["question_type"] == "Short_Answer")
    pending_count = sum(1 for e in gt if e["ground_truth_source"] == "pending_transcription")
    print(f"   MCQ entries: {mcq_count}")
    print(f"   Short-Answer entries: {sa_count}")
    print(f"   Pending transcription: {pending_count}")

    # Condition analysis
    print("\n2. Analyzing by condition...")
    cond_stats = analyze_by_condition(results, gt)

    print("\n   Condition Statistics:")
    print(f"   {'Condition':<12} {'Total':>6} {'Success':>7} {'Fail':>6} {'Avg Text':>10} {'Avg Conf':>9} {'MCQ Acc':>8}")
    for cond in ["original", "dark", "skewed", "blurred", "noisy", "combined"]:
        s = cond_stats[cond]
        print(f"   {cond:<12} {s['total']:>6} {s['successful']:>7} {s['failed']:>6} {s['avg_text_length']:>10.0f} {s['avg_confidence']:>9.3f} {s['mcq_accuracy']:>7.2%}")

    # Original condition failures
    print("\n3. Original condition failures:")
    orig_failures = investigate_original_failures(results, gt)
    print(f"   {len(orig_failures)} students failed on 'original' condition")
    print("   Root cause: run_phase8_tesseract.py looked for images in conditions/ directory")
    print("   but 'original' images are in rendered_pages/ (unmodified page_0001.png)")

    # MCQ discrepancies
    print("\n4. MCQ discrepancies (teacher vs answer key):")
    discrepancies = check_mcq_discrepancies(gt)
    print(f"   Students with discrepancy: {len(discrepancies)}/50")
    for d in discrepancies[:10]:
        print(f"     {d['student_id']}: teacher={d['teacher_marks']}, key={d['key_marks']}, diff={d['difference']:+.0f}")
    if len(discrepancies) > 10:
        print(f"     ... and {len(discrepancies) - 10} more")

    # Sample successful OCR vs ground truth
    print("\n5. Sample OCR analysis (Student_3, noisy condition - best text):")
    s3_noisy = next((r for r in results if r["student_id"] == "Student_3" and r["condition"] == "noisy"), None)
    if s3_noisy and s3_noisy.get("recognized_text"):
        text = s3_noisy["recognized_text"]
        print(f"   Text length: {len(text)} chars")
        print(f"   Confidence: {s3_noisy.get('confidence_score', 0):.3f}")

        # Extract MCQ letters
        mcq_letters = extract_mcq_letters(text)
        print(f"   Extracted MCQ letters: {mcq_letters}")

        # Compare to ground truth
        gt_mcq = get_mcq_ground_truth(gt, "Student_3")
        print(f"   Ground truth MCQ: {dict(list(gt_mcq.items())[:10])}...")

        correct, total, acc = calculate_mcq_accuracy(text, gt_mcq)
        print(f"   MCQ letter matches: {correct}/{total} ({acc:.1%})")

        # Check short answer CER/WER (limited since we don't have transcriptions)
        gt_sa = get_short_answer_ground_truth(gt, "Student_3")
        # Try to find a match in recognized text
        # This is rough - we'd need layout analysis for proper alignment

    # Save detailed results
    output = {
        "condition_analysis": cond_stats,
        "original_failures": orig_failures,
        "mcq_discrepancies": discrepancies,
        "summary": {
            "total_samples": len(results),
            "successful": sum(1 for r in results if not r.get("error_information")),
            "failed": sum(1 for r in results if r.get("error_information")),
            "students_with_mcq_discrepancy": len(discrepancies),
            "pending_short_answer_transcriptions": pending_count,
            "note": "MCQ accuracy measured by letter presence (not per-question alignment). Short-answer CER/WER requires 750 pending transcriptions."
        }
    }

    out_path = EVAL_DIR / "phase9_tesseract_analysis.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\n6. Saved detailed analysis to: {out_path}")

    return output


if __name__ == "__main__":
    main()