#!/usr/bin/env python
"""Validate TrOCR on a real student page - honest output, no fabrication."""

import os
import time

from engines.trocr import TrOCREngine

# Real rendered student page with handwriting
page = None
root = os.path.join("evaluation", "rendered_pages")
for d in sorted(os.listdir(root)):
    dpath = os.path.join(root, d)
    if os.path.isdir(dpath):
        pngs = sorted(f for f in os.listdir(dpath) if f.endswith(".png"))
        if len(pngs) > 1:
            page = os.path.join(dpath, pngs[1])  # page 2 = answer page
            break

print(f"Page: {page}")
print(f"Size: {os.path.getsize(page) / 1e6:.1f} MB")

engine = TrOCREngine()
print(f"Model: {engine.version}")
print("Loading model and running inference (CPU)...")
start = time.time()
result = engine.process_image(page)
elapsed = time.time() - start

print()
print(f"Processing time : {result.processing_time_ms} ms (wall {elapsed:.1f}s)")
print(f"Confidence      : {result.confidence_score:.3f}")
print(f"Model version   : {result.model_version}")
print(f"Language        : {result.language}")
print(f"Error           : {result.error}")
print(f"Lines processed : {result.raw_output}")
print()
print("Transcription:")
print("-" * 60)
print(result.transcription if result.transcription.strip() else "(empty)")
print("-" * 60)
