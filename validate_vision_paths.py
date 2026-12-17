#!/usr/bin/env python
"""Validate Vision AI paths C (transcription) and D (direct-image grading)
on a real student page, via the working AI Gateway credential."""

import os

from dotenv import load_dotenv
load_dotenv()

from PIL import Image
from engines.vision_ai import VisionAIEngine

# Real rendered student page, downscaled to keep cost/time low
root = os.path.join("evaluation", "rendered_pages")
page = None
for d in sorted(os.listdir(root)):
    dpath = os.path.join(root, d)
    if os.path.isdir(dpath):
        pngs = sorted(f for f in os.listdir(dpath) if f.endswith(".png"))
        if len(pngs) > 1:
            page = os.path.join(dpath, pngs[1])
            break

img = Image.open(page).convert("RGB")
img.thumbnail((1000, 1400))
small = os.path.join("evaluation", "vision_test_page.png")
img.save(small)
print(f"Page: {page} -> {small} {img.size}")

engine = VisionAIEngine()
print(f"Credentials: {[c.label for c in engine._candidates]}")
print()

# ---- Path C: transcription -------------------------------------------
print("=" * 64)
print("PATH C - Vision AI transcription")
print("=" * 64)
result = engine.process_image(small)
print(f"status      : {'OK' if not result.error else 'FAILED'}")
print(f"confidence  : {result.confidence_score}")
print(f"time_ms     : {result.processing_time_ms}")
print(f"model       : {result.model_version}")
print(f"error       : {result.error}")
print()
print("transcription:")
print("-" * 64)
print(result.transcription[:2000] if result.transcription else "(empty)")
print("-" * 64)

# ---- Path D: direct-image grading ------------------------------------
print()
print("=" * 64)
print("PATH D - direct-image grading (Q1)")
print("=" * 64)
grade = engine.grade_image_directly(
    small,
    question="Which of the following is an assumption of Linear Regression?",
    answer_key="B",
    max_marks=1,
    rubric="1 mark only if the correct option B is clearly chosen.",
)
print(f"marks       : {grade.get('marks')}")
print(f"explanation : {(grade.get('explanation') or '')[:400]}")
print(f"error       : {grade.get('error')}")
