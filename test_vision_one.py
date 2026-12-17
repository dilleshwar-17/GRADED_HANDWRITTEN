#!/usr/bin/env python
"""Single-image Vision AI transcription test before batch run."""
import sys, os
sys.path.insert(0, r'C:\Users\srira\Downloads\graded_handwritten')
os.chdir(r'C:\Users\srira\Downloads\graded_handwritten')

from engines.vision_ai import VisionAIEngine

engine = VisionAIEngine()

# Find a rendered page for Student_1 (first hash dir)
import glob
pages = sorted(glob.glob('evaluation/rendered_pages/*/page_0001.png'))
print(f"Found {len(pages)} rendered pages")
if not pages:
    sys.exit(1)

test_page = pages[0]
print(f"Testing: {test_page}")

out = engine.process_image(test_page)
print(f"Error: {out.error}")
print(f"Confidence: {out.confidence_score}")
print(f"Time: {out.processing_time_ms}ms")
print(f"Model: {out.model_version}")
print(f"--- TRANSCRIPTION (first 800 chars) ---")
try:
    print(out.transcription[:800])
except UnicodeEncodeError:
    # Windows terminal can't display all Unicode
    print(out.transcription[:800].encode('ascii', 'replace').decode('ascii'))
