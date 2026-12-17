# Recognition Experiment Report

**Date:** Fri Dec 11 2026  
**Engine:** Tesseract 5.5.3.20260724 (English `eng` pack only)  
**Method:** CER/WER via `evaluation/metrics.py` on generated text images

## Status by Approach

| Approach | Status | Evidence |
|----------|--------|----------|
| A - Tesseract OCR | ✅ EXECUTED | 6 image conditions processed, CER computed |
| B - Indic document model | ❌ BLOCKED | Package not on PyPI; Hugging Face repo gated |
| C - OpenAI Vision AI | ⛔ BLOCKED PENDING API KEY | Real API call returned 401 with placeholder key; no fabricated output |

The three-approach comparison is **incomplete**: only A executed. B and C are
reported as blocked, never as zero-accuracy results.

## Approach A - Tesseract CER by Image Condition

Reference text: 6 lines of printed text rendered into an 800x1000 image, then
degraded. Preprocessing: grayscale -> autocontrast -> median filter -> binary threshold.

| Condition | CER | Error % | Confidence | Characters |
|-----------|-----|---------|------------|------------|
| original | 0.2589 | 25.89 | 0.95 | 212 |
| dark (brightness 0.3) | 0.2589 | 25.89 | 0.95 | 212 |
| noisy (sigma=25) | 0.2695 | 26.95 | 0.81 | 214 |
| blurred (radius 3) | 0.3688 | 36.88 | 0.69 | 204 |
| skewed (15 deg) | 1.0000 | 100.00 | 0.00 | 0 (no text) |
| combined | 1.0000 | 100.00 | 0.95 | 0 (no text) |

### Findings

1. **Skew is catastrophic** for Tesseract - both skewed variants produced no
   text at all (CER = 1.0). Deskewing must be part of preprocessing.
2. **Blur degrades moderately** (CER 0.26 -> 0.37) and drops confidence
   0.95 -> 0.69.
3. **Darkness and noise barely affect** this clean synthetic text - real
   handwriting is expected to be more sensitive.
4. Even the original scores CER 0.26 because line breaks/structure are
   altered by OCR - the metric reflects exact layout loss.

## Limitations

- Test images are generated printed text, **not** actual student handwriting.
  Handwritten CER is expected to be substantially worse.
- PDF pages could not be rendered (poppler missing), so the experiment used
  generated images instead of dataset pages.
- Only the English language pack is installed.
- Human transcriptions of actual student sheets do not exist yet, so CER
  against real handwriting is not computable at this time.

## Next Steps

1. Install poppler -> render actual student PDF pages.
2. Create verified human transcriptions for a sample.
3. Re-run CER per condition on handwritten pages.
4. Install and validate an Indic handwriting model (Approach B).
5. Configure the Vision API key -> run Approach C.
