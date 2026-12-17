#!/usr/bin/env python
"""Phase 14 Task 4 - skew robustness analysis.

Estimates skew via projection-profile variance, deskews, and measures the
effect. CER is computed only where ground truth exists (synthetic text);
for real student pages we report transcription length / confidence deltas
since no human transcription exists yet.

Writes evaluation/phase14_skew_results.json
"""

import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from engines.tesseract import TesseractEngine
from evaluation.metrics import character_error_rate

os.chdir(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join("evaluation", "skew")
os.makedirs(OUT, exist_ok=True)

engine = TesseractEngine()


def estimate_skew_angle(image: Image.Image, limit: float = 15.0, step: float = 0.5) -> float:
    """Estimate skew by maximizing the variance of the horizontal projection.

    For correctly oriented text the row-darkness histogram has sharp peaks
    (text lines), giving high variance. Rotating away from the true angle
    blurs those peaks.
    """
    gray = image.convert("L")
    # Downscale for speed
    w, h = gray.size
    scale = 1.0
    if max(w, h) > 1000:
        scale = 1000.0 / max(w, h)
        gray = gray.resize((int(w * scale), int(h * scale)))
    arr = np.array(gray)
    binary = (arr < 160).astype(np.float32)

    best_angle, best_score = 0.0, -1.0
    angle = -limit
    while angle <= limit:
        rotated = np.array(
            Image.fromarray((binary * 255).astype(np.uint8)).rotate(
                angle, expand=False, fillcolor=0
            )
        )
        projection = rotated.sum(axis=1).astype(np.float64)
        score = projection.var()
        if score > best_score:
            best_score, best_angle = score, angle
        angle += step
    return best_angle


def deskew(image: Image.Image) -> tuple[Image.Image, float]:
    angle = estimate_skew_angle(image)
    if abs(angle) < 0.6:
        return image, 0.0
    return image.rotate(angle, expand=True, fillcolor="white", resample=Image.BICUBIC), angle


def ocr(image: Image.Image) -> dict:
    path = os.path.join(OUT, "_tmp_ocr.png")
    image.save(path)
    r = engine.process_image(path, languages=["eng"])
    os.unlink(path)
    return {
        "length": len(r.transcription or ""),
        "confidence": r.confidence_score,
        "error": r.error,
        "text": r.transcription or "",
    }


# ── Reference text (ground truth available) ───────────────────────────
reference = (
    "The answer is B.\n"
    "Linear regression assumes little or no autocorrelation.\n"
    "The sum of residuals should be zero.\n"
    "Hamming distance is used for categorical variables."
)

img = Image.new("RGB", (900, 500), "white")
draw = ImageDraw.Draw(img)
try:
    font = ImageFont.truetype("arial.ttf", 28)
except Exception:
    font = ImageFont.load_default()
y = 40
for line in reference.split("\n"):
    draw.text((30, y), line, fill="black", font=font)
    y += 60

results = {"synthetic": [], "real_page": []}

print("=" * 64)
print("Synthetic text (CER computable)")
print("=" * 64)
for skew in [0, 5, 10, 15]:
    skewed = img.rotate(-skew, expand=True, fillcolor="white") if skew else img
    baseline = ocr(skewed)
    corrected, angle = deskew(skewed)
    after = ocr(corrected)

    cer_before = character_error_rate(reference, baseline["text"])
    cer_after = character_error_rate(reference, after["text"])
    entry = {
        "induced_skew": skew,
        "estimated_angle": angle,
        "before": {"length": baseline["length"], "confidence": baseline["confidence"], "cer": round(cer_before, 4)},
        "after": {"length": after["length"], "confidence": after["confidence"], "cer": round(cer_after, 4)},
    }
    results["synthetic"].append(entry)
    print(f"  skew {skew:>2}deg -> estimated {angle:+.1f}deg | CER {cer_before:.3f} -> {cer_after:.3f} | "
          f"conf {baseline['confidence']:.2f} -> {after['confidence']:.2f}")

# ── Real student page ─────────────────────────────────────────────────
print()
print("=" * 64)
print("Real student page (no human transcription - deltas only)")
print("=" * 64)

rendered_root = os.path.join("evaluation", "rendered_pages")
page_path = None
if os.path.isdir(rendered_root):
    for d in sorted(os.listdir(rendered_root)):
        dpath = os.path.join(rendered_root, d)
        if os.path.isdir(dpath):
            pngs = sorted(f for f in os.listdir(dpath) if f.endswith(".png"))
            if pngs:
                page_path = os.path.join(dpath, pngs[0])
                break

if page_path:
    page = Image.open(page_path).convert("RGB")
    # downscale for tractable OCR time
    page.thumbnail((1400, 2000))
    print(f"  page: {page_path} size={page.size}")

    est_angle = estimate_skew_angle(page)
    print(f"  estimated skew of original page: {est_angle:+.1f} deg (0 = already straight)")

    base = ocr(page)
    print(f"  original: length={base['length']} conf={base['confidence']:.2f} err={base['error']}")

    for skew in [5, 10]:
        skewed = page.rotate(-skew, expand=True, fillcolor="white")
        before = ocr(skewed)
        corrected, angle = deskew(skewed)
        after = ocr(corrected)
        results["real_page"].append({
            "induced_skew": skew,
            "estimated_angle": angle,
            "before": {"length": before["length"], "confidence": before["confidence"]},
            "after": {"length": after["length"], "confidence": after["confidence"]},
        })
        print(f"  skew {skew:>2}deg -> estimated {angle:+.1f}deg | length {before['length']:>4} -> {after['length']:>4} | "
              f"conf {before['confidence']:.2f} -> {after['confidence']:.2f}")
else:
    print("  No rendered page available")

with open(os.path.join("evaluation", "phase14_skew_results.json"), "w") as f:
    json.dump(results, f, indent=2)
print()
print("Saved evaluation/phase14_skew_results.json")
