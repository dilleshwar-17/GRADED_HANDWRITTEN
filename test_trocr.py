#!/usr/bin/env python
"""Test TrOCR on a single image."""
import sys, os
sys.path.insert(0, r'C:\Users\srira\Downloads\graded_handwritten')
os.chdir(r'C:\Users\srira\Downloads\graded_handwritten')

import glob
from engines.trocr import TrOCREngine

engine = TrOCREngine()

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
print(f"--- TRANSCRIPTION ---")
try:
    print(out.transcription)
except UnicodeEncodeError:
    print(out.transcription.encode('ascii', 'replace').decode('ascii'))
