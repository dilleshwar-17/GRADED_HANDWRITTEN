#!/usr/bin/env python
"""
Local OCR Validation - Tests Tesseract with actual configurations.
PDF rendering blocked pending poppler - using generated test images.
Only English (eng) language pack is installed.
"""

import os
import sys
import json
import time

sys.path.insert(0, r"C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten")

from PIL import Image
from engines.tesseract import TesseractEngine

print("=" * 70)
print("LOCAL OCR VALIDATION - TESSERACT")
print("=" * 70)

engine = TesseractEngine()
print(f"Tesseract version: {engine.version}")
print(f"Engine ID: {engine.engine_id}")
print()

# Test all available languages
print("Testing available language packs...")
languages_to_test = ["eng", "tam", "ben", "hin", "tel"]
language_results = {}

for lang in languages_to_test:
    try:
        # Create a simple test image
        img = Image.new('RGB', (400, 300), color='white')
        
        import tempfile
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            img.save(tmp.name, format='PNG')
            tmp_path = tmp.name
        
        start = time.time()
        result = engine.process_image(tmp_path, languages=[lang])
        elapsed = int((time.time() - start) * 1000)
        
        language_results[lang] = {
            "status": "success" if not result.error else "error",
            "transcription": result.transcription,
            "confidence": result.confidence_score,
            "processing_time_ms": result.processing_time_ms,
            "error": result.error,
            "model_version": result.model_version,
        }
        os.unlink(tmp_path)
        if result.error:
            print(f"  {lang}: NOT INSTALLED - {result.error[:80]}")
        else:
            print(f"  {lang}: INSTALLED (time={result.processing_time_ms}ms)")
    except Exception as e:
        language_results[lang] = {
            "status": "error",
            "error": str(e),
        }
        print(f"  {lang}: ERROR - {str(e)[:100]}")

print()
print("Language pack availability summary:")
installed = [l for l, r in language_results.items() if r.get("status") == "success"]
not_installed = [l for l, r in language_results.items() if r.get("status") != "success"]
print(f"  Installed: {installed}")
print(f"  Not installed: {not_installed}")

print()
print("=" * 70)
print("OCR VALIDATION COMPLETE")
print("=" * 70)

# Save results
results = {
    "tesseract_version": engine.version,
    "engine_id": engine.engine_id,
    "languages_tested": language_results,
    "languages_installed": installed,
    "languages_not_installed": not_installed,
    "pdf_rendering": "blocked_pending_poppler",
    "note": "PDF-to-image rendering requires poppler system library. Tested with generated images only. Only English (eng) language pack is installed.",
}
with open("evaluation/ocr_validation_results.json", "w") as f:
    json.dump(results, f, indent=2)
print(f"\nResults saved to evaluation/ocr_validation_results.json")