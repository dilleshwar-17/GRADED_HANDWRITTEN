#!/usr/bin/env python
"""Phase 8: Handwriting Recognition Experiments - Tesseract Approach A"""

import json
import os
import time
from datetime import datetime
from PIL import Image
import pytesseract

# Configuration
EVAL_DIR = "evaluation"
RESULTS_DIR = "evaluation/results/tesseract"
HASH_TO_STUDENT = {
    "0179e730e570f044": "Student_1",
    "0f2450f5ce5d4b2f": "Student_2",
    "10e9607b612fbcc4": "Student_3",
    "261667c6c62ba058": "Student_4",
    "26f6187c52dba516": "Student_5",
    "2b0fe776e380a75e": "Student_6",
    "2e76dc673d06bf50": "Student_7",
    "3b20a75dd866bb7f": "Student_8",
    "3bea8ea127a6184f": "Student_9",
    "3e984138fa96f81b": "Student_10",
    "3fee6b404cca4f7b": "Student_11",
    "4574939df98a51fa": "Student_12",
    "4a41fc30a0ac6aee": "Student_13",
    "51b1ebbca6d28e50": "Student_14",
    "55813eee8ea9d944": "Student_15",
    "5844fcf7eddefa1e": "Student_16",
    "5a5da62890c83901": "Student_17",
    "5b16b5734fafaaff": "Student_18",
    "5c673b9847d2427a": "Student_19",
    "5cbb9199304a77ed": "Student_20",
    "621d48ea2b07f402": "Student_21",
    "68622bdd43848e17": "Student_22",
    "6b3162dbc2d9b592": "Student_23",
    "76d31a3c784797d5": "Student_24",
    "8de1de5b92bd9e68": "Student_25",
    "91a8e0ccb4f800a7": "Student_26",
    "941f0abf70624cb3": "Student_27",
    "98a5440c96bf17ac": "Student_28",
    "9eb4d8a2b25accfc": "Student_29",
    "a64e1e6890fc46e4": "Student_30",
    "a6fac7648dd8d4e8": "Student_31",
    "b3a716e9112ddd6c": "Student_32",
    "b49444fb96457a21": "Student_33",
    "b69692b6c04552b0": "Student_34",
    "ba7a9027cb2258a5": "Student_35",
    "c59941898efb48c4": "Student_36",
    "c6c01b8983acd4f6": "Student_37",
    "ccde2fdeec4170ce": "Student_38",
    "cd5ec359b2254fe4": "Student_39",
    "d274d02c6b45eade": "Student_40",
    "d4b9b9da4c579960": "Student_41",
    "d5177784dd230d42": "Student_42",
    "d74efac0a8f2e3ac": "Student_43",
    "d92dfd9886e1363f": "Student_44",
    "e3dfee5b42ba3b96": "Student_45",
    "e7416006be0b9be0": "Student_46",
    "e83bb57e515efe89": "Student_47",
    "e901ade9ecd8eb6a": "Student_48",
    "ec3831ed8b3cbce5": "Student_49",
    "ee0f38450ffd5e97": "Student_50",
}

CONDITIONS = ["original", "dark", "skewed", "blurred", "noisy", "combined"]

def get_condition_image_path(hash_dir, condition, page="page_0001.png"):
    """Get the path to a condition variant image.

    - 'original' pages live in evaluation/rendered_pages/{hash}/page_000N.png
    - degraded variants live in evaluation/images/conditions/{hash}/{condition}_page_000N.png
    """
    if condition == "original":
        rendered_dir = os.path.join(EVAL_DIR, "rendered_pages", hash_dir)
        page_path = os.path.join(rendered_dir, page)
        if os.path.exists(page_path):
            return page_path
        # Fall back to the first page file present
        if os.path.isdir(rendered_dir):
            for f in sorted(os.listdir(rendered_dir)):
                if f.startswith("page_") and f.endswith(".png"):
                    return os.path.join(rendered_dir, f)
        return None

    # Degraded condition: look in the conditions directory
    conditions_dir = os.path.join(EVAL_DIR, "images", "conditions", hash_dir)
    cond_path = os.path.join(conditions_dir, f"{condition}_{page}")
    if os.path.exists(cond_path):
        return cond_path

    return None

def process_student(hash_dir, student_id, condition, results_dir):
    """Process a single student-condition pair with Tesseract."""
    # Try to find the image
    img_path = get_condition_image_path(hash_dir, condition)

    if img_path is None or not os.path.exists(img_path):
        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "tesseract",
            "model_identifier": "tesseract-5.5.3",
            "recognized_text": "",
            "processing_duration_ms": 0,
            "api_cost_estimate": 0.0,
            "error_information": f"Image not found for condition={condition}, hash={hash_dir}",
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "en"
        }

    start_time = time.time()

    try:
        img = Image.open(img_path).convert("L")

        # Downscale if very wide (preserving handwriting readability)
        max_width = int(os.environ.get("OCR_MAX_WIDTH", "1200"))
        if max_width and img.width > max_width:
            ratio = max_width / img.width
            img = img.resize((max_width, max(1, int(img.height * ratio))))

        # Extract text with Tesseract
        transcription = pytesseract.image_to_string(img, lang="eng")

        # Extract confidence data
        data = pytesseract.image_to_data(img, lang="eng", output_type=pytesseract.Output.DICT)
        confidences = [c for c in data.get('conf', []) if c != -1]
        avg_confidence = float(sum(confidences) / len(confidences)) / 100.0 if confidences else 0.0

        processing_time_ms = int((time.time() - start_time) * 1000)

        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "tesseract",
            "model_identifier": "tesseract-5.5.3",
            "recognized_text": transcription.strip(),
            "processing_duration_ms": processing_time_ms,
            "api_cost_estimate": 0.0,
            "confidence_score": max(0.0, min(1.0, avg_confidence)),
            "error_information": None,
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "en"
        }

    except Exception as e:
        processing_time_ms = int((time.time() - start_time) * 1000)
        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "tesseract",
            "model_identifier": "tesseract-5.5.3",
            "recognized_text": "",
            "processing_duration_ms": processing_time_ms,
            "api_cost_estimate": 0.0,
            "error_information": f"{type(e).__name__}: {str(e)}",
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "en"
        }

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    # Process all 50 students × 6 conditions = 300 samples
    results = []
    for hash_dir, student_id in HASH_TO_STUDENT.items():
        for condition in CONDITIONS:
            result = process_student(hash_dir, student_id, condition, RESULTS_DIR)
            results.append(result)

            # Save individual result
            safe_condition = condition.replace(" ", "_")
            output_path = os.path.join(RESULTS_DIR, f"{student_id}_{safe_condition}.json")
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(result, f, indent=2, ensure_ascii=False)

    # Save summary
    summary_path = os.path.join(RESULTS_DIR, "summary.json")
    summary = {
        "total_samples": len(results),
        "students": 50,
        "conditions": CONDITIONS,
        "approach": "tesseract",
        "model": "tesseract-5.5.3",
        "results": results
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    # Print statistics
    successful = sum(1 for r in results if r["error_information"] is None)
    failed = sum(1 for r in results if r["error_information"] is not None)
    print(f"Tesseract Phase 8 Complete:")
    print(f"  Total samples: {len(results)}")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Results saved to: {RESULTS_DIR}")
    print(f"  Summary saved to: {summary_path}")

    # Calculate basic CER if ground truth available
    ground_truth_path = os.path.join(EVAL_DIR, "ground_truth.json")
    if os.path.exists(ground_truth_path):
        with open(ground_truth_path, "r", encoding="utf-8") as f:
            ground_truth = json.load(f)

        # Simple CER calculation on first student as sample
        sample = results[0]
        if sample["recognized_text"]:
            from jiwer import cer, wer
            # Get corresponding ground truth entries
            student_gt = [g for g in ground_truth if g["student_id"] == sample["student_id"]]
            if student_gt:
                gt_text = " ".join([g.get("correct_answer", "") + " " + g.get("student_answer", "") for g in student_gt[:5]])
                predicted = sample["recognized_text"]
                # This is a simplified illustration
                print(f"  Sample CER (first student): calculation requires jiwer alignment")

    return results

if __name__ == "__main__":
    main()