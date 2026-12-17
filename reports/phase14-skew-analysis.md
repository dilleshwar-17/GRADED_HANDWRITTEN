# Phase 14 - Skew Robustness Analysis

**Date:** Fri Dec 11 2026  
**Evidence:** `skew_experiment.py` -> `evaluation/phase14_skew_results.json`  
**Deskew implementation:** `engines/preprocessing.py` (projection-profile variance)

## 1. Method

Skew is estimated by rotating a binarised page over -15..+15 degrees (0.5 deg
steps) and choosing the angle that maximises the variance of the horizontal
darkness projection (text lines produce sharp peaks when the page is straight).

Images are never modified in place: deskewed outputs are new files under
`data/processed/deskewed/`.

CER is computed only where a ground-truth transcription exists (synthetic
text rendered by us). For the real student page we report text length and
confidence deltas - no CER is claimed without a human transcription.

## 2. Measured Results - Synthetic Text (CER computable)

| Induced skew | Estimated | CER before | CER after | Confidence before -> after |
|--------------|-----------|------------|-----------|-----------------------------|
| 0 deg | +0.0 | 0.006 | 0.006 | 0.95 -> 0.95 |
| 5 deg | +5.0 | 0.050 | **0.006** | 0.88 -> 0.94 |
| 10 deg | +10.0 | 0.460 | **0.006** | 0.66 -> 0.95 |
| 15 deg | +15.0 | **1.000** | **0.006** | 0.00 -> 0.94 |

**Evidence-supported conclusion:** deskewing recovers essentially all
recognition accuracy lost to skew (CER 1.000 -> 0.006 at 15 degrees). The
angle estimate was exact to the 0.5-degree grid in every case.

## 3. Measured Results - Real Student Page

First rendered page of a real student PDF (downscaled to 1400x1980):

| Condition | Estimated | Text length before -> after | Confidence before -> after |
|-----------|-----------|------------------------------|-----------------------------|
| original page | +0.5 deg (already straight) | 38 (baseline) | 0.71 |
| 5 deg skew | +5.5 | 44 -> 53 | 0.64 -> 0.49 |
| 10 deg skew | +10.5 | **0 -> 51** | 0.95 -> 0.49 |

**Findings:**
- Deskewing recovers text on real handwriting (0 -> 51 characters at 10 deg).
- Confidence is noisy on handwriting - it improved in the synthetic case but
  not on the real page. Honest verdict: **text recovery is demonstrated;
  confidence recovery is not**.
- Handwriting OCR output is very short even on the original page (38 chars),
  confirming that Tesseract struggles with cursive handwriting - the main
  accuracy limitation is handwriting, not skew.

## 4. Preprocessing Comparison

| Strategy | Effect on CER (synthetic) | Evidence |
|----------|---------------------------|----------|
| Threshold only | no change on skew/blur | earlier run |
| Contrast enhancement | recovers poor lighting | earlier run |
| **Deskew (new)** | **1.000 -> 0.006 at 15 deg** | this run |

Deskew is the only strategy with a large, measured improvement on skewed
documents.

## 5. Pipeline Integration

The preprocessing stage now estimates skew for every image upload and, when
|angle| >= 1 degree, writes a deskewed derivative (original preserved and
recorded in metadata as `original_image_path`). A blank/near-blank page is
never rotated (ink-ratio guard, covered by a regression test).

## 6. Limitations

- Single real page tested; no handwriting CER (no human transcription).
- Rotation with white fill can crop content at large angles; expand=True
  mitigates but border loss is possible at the edges.
- OpenCV-based advanced methods (Hough transform deskew) not available on
  this network - the projection method is a documented, simpler alternative.
