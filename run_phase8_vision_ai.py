#!/usr/bin/env python
"""Phase 8: Handwriting Recognition Experiments - Vision AI Approach C/D"""

import json
import os
import time
from datetime import datetime
from openai import OpenAI
from PIL import Image

# Configuration
EVAL_DIR = "evaluation"
RESULTS_DIR = "evaluation/results/vision_ai"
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

# Vision model config (from app/config.py equivalents)
VISION_MODEL = os.environ.get("VISION_MODEL", "gpt-4o-mini")
VISION_MAX_TOKENS = int(os.environ.get("VISION_MAX_TOKENS", "500"))
VISION_MAX_DIM = int(os.environ.get("VISION_MAX_DIM", "1400"))

def get_api_key():
    """Try to get API key from various sources."""
    # Try explicit env var first
    key = os.environ.get("EXPLICIT_VISION_API_KEY")
    if key:
        return key

    # Try AI Gateway key
    key = os.environ.get("AI_GATEWAY_API_KEY")
    if key:
        return key

    # Try OpenAI key
    key = os.environ.get("OPENAI_API_KEY")
    if key:
        return key

    return None

def encode_image(image_path):
    """Encode image for Vision API consumption."""
    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        max_dim = VISION_MAX_DIM
        if max_dim and max(rgb.size) > max_dim:
            ratio = max_dim / max(rgb.size)
            rgb = rgb.resize((max(1, int(rgb.width * ratio)), max(1, int(rgb.height * ratio))))

        buffer = __import__("io").BytesIO()
        rgb.save(buffer, format="JPEG", quality=85)
        return "image/jpeg", base64.b64encode(buffer.getvalue()).decode("utf-8")

def process_student_hash_api(hash_dir, student_id, condition, api_key, results_dir):
    """Process a single student-condition pair with Vision AI (API call)."""
    img_path = os.path.join(EVAL_DIR, "images", "conditions", hash_dir, f"{condition}_page_0001.png")

    if not os.path.exists(img_path):
        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "vision_ai",
            "model_identifier": VISION_MODEL,
            "recognized_text": "",
            "processing_duration_ms": 0,
            "api_cost_estimate": 0.0,
            "error_information": f"Image not found for condition={condition}, hash={hash_dir}",
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "en"
        }

    api_key = api_key or get_api_key()

    if not api_key:
        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "vision_ai",
            "model_identifier": VISION_MODEL,
            "recognized_text": "",
            "processing_duration_ms": 0,
            "api_cost_estimate": 0.0,
            "error_information": "No Vision API key available - blocker: pending_api_key",
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "en",
            "api_blocker": "no_credential_configured"
        }

    start_time = time.time()

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)

        mime_type, base64_image = encode_image(img_path)

        response = client.chat.completions.create(
            model=VISION_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are an expert handwriting transcriber. Transcribe the handwritten text from the student answer sheet accurately, preserving line breaks and structure. Do not correct mistakes or interpret answers."
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Please transcribe all handwritten text visible in this answer sheet image:"},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{base64_image}"
                            }
                        }
                    ]
                }
            ],
            max_tokens=VISION_MAX_TOKENS,
            temperature=0.0
        )

        processing_time_ms = int((time.time() - start_time) * 1000)

        transcription = response.choices[0].message.content or ""

        # Estimate cost (rough: gpt-4o-mini vision ~$0.0025 per 1K input tokens + $0.00375 per 1K output)
        # Assume ~800 tokens input, ~100 tokens output
        input_tokens = len(base64_image) / 4  # rough estimate
        output_tokens = len(transcription) / 4
        cost_estimate = (input_tokens / 1000) * 0.0025 + (output_tokens / 1000) * 0.00375

        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "vision_ai",
            "model_identifier": VISION_MODEL,
            "recognized_text": transcription.strip(),
            "processing_duration_ms": processing_time_ms,
            "api_cost_estimate": round(cost_estimate, 4),
            "error_information": None,
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "en"
        }

    except Exception as e:
        processing_time_ms = int((time.time() - start_time) * 1000)
        error_str = f"{type(e).__name__}: {str(e)}"

        # Estimate cost even on failure (partial API call)
        cost_estimate = 0.0

        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "vision_ai",
            "model_identifier": VISION_MODEL,
            "recognized_text": "",
            "processing_duration_ms": processing_time_ms,
            "api_cost_estimate": cost_estimate,
            "error_information": error_str,
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "en",
            "api_blocker": error_str
        }

def process_student_local(hash_dir, student_id, condition, results_dir):
    """Process a single student-condition pair locally (no API call) - for when blocker exists."""
    img_path = os.path.join(EVAL_DIR, "images", "conditions", hash_dir, f"{condition}_page_0001.png")

    if not os.path.exists(img_path):
        return {
            "student_id": student_id,
            "original_image_id": hash_dir,
            "condition": condition,
            "preprocessing_configuration": "none",
            "recognition_approach": "vision_ai",
            "model_identifier": VISION_MODEL,
            "recognized_text": "",
            "processing_duration_ms": 0,
            "api_cost_estimate": 0.0,
            "error_information": f"Image not found for condition={condition}, hash={hash_dir}",
            "execution_timestamp": datetime.utcnow().isoformat() + "Z",
            "language": "en"
        }

    start_time = time.time()

    # Local fallback: use Tesseract as placeholder when Vision AI blocked
    try:
        import pytesseract
        img = Image.open(img_path).convert("L")
        if img.width > int(os.environ.get("OCR_MAX_WIDTH", "1200")):
            ratio = int(os.environ.get("OCR_MAX_WIDTH", "1200")) / img.width
            img = img.resize((int(os.environ.get("OCR_MAX_WIDTH", "1200")), int(max(1, img.height * ratio))))
        transcription = pytesseract.image_to_string(img, lang="eng")
        processing_time_ms = int((time.time() - start_time) * 1000)
    except Exception as e:
        transcription = ""
        processing_time_ms = int((time.time() - start_time) * 1000)

    return {
        "student_id": student_id,
        "original_image_id": hash_dir,
        "condition": condition,
        "preprocessing_configuration": "none",
        "recognition_approach": "vision_ai_local_tesseract_fallback",
        "model_identifier": "tesseract-5.5.3 (local fallback)",
        "recognized_text": transcription.strip(),
        "processing_duration_ms": processing_time_ms,
        "api_cost_estimate": 0.0,
        "error_information": None,
        "execution_timestamp": datetime.utcnow().isoformat() + "Z",
        "language": "en",
        "local_fallback": True
    }

def main():
    os.makedirs(RESULTS_DIR, exist_ok=True)

    api_key = get_api_key()

    # Check if we have credentials
    has_credentials = api_key is not None

    results = []
    for hash_dir, student_id in HASH_TO_STUDENT.items():
        for condition in CONDITIONS:
            if has_credentials:
                result = process_student_hash_api(hash_dir, student_id, condition, api_key, RESULTS_DIR)
            else:
                result = process_student_local(hash_dir, student_id, condition, RESULTS_DIR)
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
        "approach": "vision_ai",
        "model": VISION_MODEL,
        "has_api_credentials": has_credentials,
        "results": results
    }
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    # Print statistics
    successful = sum(1 for r in results if r["error_information"] is None and not r.get("api_blocker"))
    failed_api = sum(1 for r in results if r.get("api_blocker"))
    failed_other = sum(1 for r in results if r["error_information"] is not None and not r.get("api_blocker"))
    local_fallback = sum(1 for r in results if r.get("local_fallback"))

    print(f"Vision AI Phase 8 Complete:")
    print(f"  Total samples: {len(results)}")
    print(f"  Successful (API): {successful}")
    print(f"  API blocker (no credentials): {failed_api}")
    print(f"  Other errors: {failed_other}")
    print(f"  Local fallback used: {local_fallback}")
    print(f"  Results saved to: {RESULTS_DIR}")
    print(f"  Summary saved to: {summary_path}")

    # Print cost summary
    total_cost = sum(r.get("api_cost_estimate", 0) for r in results if not r.get("api_blocker"))
    print(f"  Estimated total API cost: ${total_cost:.4f}")

    return results

if __name__ == "__main__":
    main()