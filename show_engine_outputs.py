#!/usr/bin/env python
"""Show actual OCR (A) and document-model (B) output for a real student page."""

import os

os.environ.setdefault("TESSDATA_PREFIX", r"C:\Program Files\Tesseract-OCR\tessdata")

from engines.tesseract import TesseractEngine

# Pick a rendered real student page set and try several pages
rendered_root = os.path.join("evaluation", "rendered_pages")
page_candidates = []
for d in sorted(os.listdir(rendered_root)):
    dpath = os.path.join(rendered_root, d)
    if os.path.isdir(dpath):
        pngs = sorted(f for f in os.listdir(dpath) if f.endswith(".png"))
        page_candidates = [os.path.join(dpath, p) for p in pngs]
        if page_candidates:
            break

print("=" * 70)
print("SOURCE: real student pages (rendered from original Student PDF)")
for p in page_candidates:
    print(f"  {p}")
print("=" * 70)

# ---- Approach A: Tesseract on each page ------------------------------
engine = TesseractEngine()
page_results = []
for page_path in page_candidates:
    result = engine.process_image(page_path, languages=["eng"])
    page_results.append((page_path, result))
    print()
    print(f"APPROACH A - TESSERACT OCR  [{os.path.basename(page_path)}]")
    print("-" * 70)
    print(f"confidence={result.confidence_score:.3f}  time_ms={result.processing_time_ms}  error={result.error}")
    text = result.transcription.strip()
    if text:
        print(text[:1500])
        if len(text) > 1500:
            print(f"... ({len(text)} chars total)")
    else:
        print("(empty - no text detected)")
    print("-" * 70)

best_page, best_result = max(page_results, key=lambda x: len(x[1].transcription))
print()
print(f"BEST PAGE: {os.path.basename(best_page)} with {len(best_result.transcription)} chars")

# ---- Approach B: document model --------------------------------------
print()
print("APPROACH B - HANDWRITING DOCUMENT MODEL (IndicDocParser/IndicOCR)")
print("-" * 70)

# Use the pipeline's real implementation of approach B
from app.db import SessionLocal
from app.orchestrator.job_manager import JobManager
from app.orchestrator.config_manager import ConfigManager
from app.orchestrator.pipeline_stages import PipelineStages

db = SessionLocal()
stages = PipelineStages(JobManager(db), ConfigManager(db))
result_b = stages._run_indic_recognition(best_page, ["eng"])
db.close()

for key, value in result_b.items():
    print(f"{key:15s}: {value}")
print("-" * 70)
print("STATUS: BLOCKED - no model was run, so there is no transcription to show.")
