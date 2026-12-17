#!/usr/bin/env python
"""Phase 8: Handwriting Recognition Experiments - TrOCR Approach B"""

import json
import os
import time
from datetime import datetime
from PIL import Image
import numpy as np

# Configuration
EVAL_DIR = "evaluation"
RESULTS_DIR = "evaluation/results/trocr"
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

try:
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel
    import torch
    TORCR_AVAILABLE = True
    print("TrOCR model dependencies available")
except ImportError as e:
    TORCR_AVAILABLE = False
    print(f"TrOCR not available: {e}")

def segment_lines(image):
    """Split a page into text-line crops using horizontal projection."""
    gray = np.array(image.convert("L"))
    ink = (gray < 160).astype(np.uint8)
    if ink.mean() < 0.0005:
        return []

    rows = ink.sum(axis=1)
    threshold = max(2, rows.max() * 0.02)

    lines = []
    in_line = False
    start = 0
    for y, value in enumerate(rows):
        if value > threshold and not in_line:
            in_line, start = True, y
        elif value <= threshold and in_line:
            in_line = False
            if y - start >= 8:
                lines.append((start, y))
    if in_line and len(rows) - start >= 8:
        lines.append((start, len(rows)))

    crops = []
    for top, bottom in lines[:12]:  # MAX_LINES=12
        pad = 4
        crop = image.crop((0, max(0, top - pad), image.width, min(image.height, bottom + pad)))
        crops.append(crop)
    return crops

def process_student(hash_dir, student_id, condition, results_dir):
    """Process a single student-condition pair with TrOCR."""
    img_path = os.path.join(EVAL_DIR, "images", "conditions", hash_dir, f"{condition}_page_0001.png")

    if not os.path.exists(img_path):
        # Try alternative paths
        alt_paths = [
            os.path.join(EVAL_DIR, "rendered_pages", hash_dir, "page_0001.png"),
        ]
        img_path = None
        for p in alt_paths:
            if os.path.exists(p):
                img_path = p
                break

    if img_path is None or not os.path.exists(img_path):
        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "trocr",
            "model_identifier": "microsoft/trocr-base-handwritten",
            "recognized_text": "",
            "processing_duration_ms": 0,
            "api_cost_estimate": 0.0,
            "error_information": f"Image not found for condition={condition}, hash={hash_dir}",
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "latin-script"
        }

    start_time = time.time()

    try:
        if not TORCR_AVAILABLE:
            raise ImportError("TrOCR model not available - dependencies missing")

        img = Image.open(img_path).convert("RGB")

        # Cap working size for CPU tractability
        if img.width > 1600:
            ratio = 1600 / img.width
            img = img.resize((1600, int(img.height * ratio)))

        # Segment into lines
        crops = segment_lines(img) or [img]

        # Run TrOCR recognition
        processor = TrOCRProcessor.from_pretrained("microsoft/trocr-base-handwritten")
        model = VisionEncoderDecoderModel.from_pretrained("microsoft/trocr-base-handwritten")
        model.eval()

        # Batch process
        images = [c.convert("RGB") for c in crops]
        pixel_values = processor(images=images, return_tensors="pt").pixel_values

        with torch.no_grad():
            outputs = model.generate(
                pixel_values,
                max_length=64,
                output_scores=True,
                return_dict_in_generate=True,
            )

        texts = processor.batch_decode(outputs.sequences, skip_special_tokens=True)

        # Calculate confidences
        transition = model.compute_transition_scores(
            outputs.sequences, outputs.scores, normalize_logits=True
        )
        confidences = [
            max(0.0, min(1.0, float(torch.exp(row.mean()).item())))
            for row in transition
        ]

        # Filter pairs where text is non-empty
        pairs = [(t, c) for t, c in zip(texts, confidences) if t.strip()]

        processing_time_ms = int((time.time() - start_time) * 1000)

        transcription = "\n".join(t for t, _ in pairs)

        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "trocr",
            "model_identifier": "microsoft/trocr-base-handwritten",
            "recognized_text": transcription,
            "processing_duration_ms": processing_time_ms,
            "api_cost_estimate": 0.0,
            "confidence_score": (sum(c for _, c in pairs) / len(pairs)) if pairs else 0.0,
            "error_information": None,
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "latin-script"
        }

    except Exception as e:
        processing_time_ms = int((time.time() - start_time) * 1000)
        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "trocr",
            "model_identifier": "microsoft/trocr-base-handwritten",
            "recognized_text": "",
            "processing_duration_ms": processing_time_ms,
            "api_cost_estimate": 0.0,
            "error_information": f"{type(e).__name__}: {str(e)}",
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "latin-script"
        }

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)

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
        "approach": "trocr",
        "model": "microsoft/trocr-base-handwritten",
        "results": results
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    # Print statistics
    successful = sum(1 for r in results if r["error_information"] is None)
    failed = sum(1 for r in results if r["error_information"] is not None)
    print(f"TrOCR Phase 8 Complete:")
    print(f"  Total samples: {len(results)}")
    print(f"  Successful: {successful}")
    print(f"  Failed: {failed}")
    print(f"  Results saved to: {RESULTS_DIR}")
    print(f"  Summary saved to: {summary_path}")

    return results

if __name__ == "__main__":
    main()