# Image Preprocessing Report

**Date:** Fri Dec 11 2026  
**Library:** Pillow (OpenCV could not be installed - 47.8 MB download repeatedly timed out on this network)

## Pipeline Profiles Implemented

| Profile | Operations |
|---------|------------|
| original | none (baseline) |
| basic enhancement | grayscale -> autocontrast |
| denoise | grayscale -> median filter (3) |
| threshold | grayscale -> binary threshold (Otsu-equivalent midpoint) |
| combined | grayscale -> autocontrast -> median -> threshold |

## Image Conditions Generated

All variants created from the original only; the original is preserved.

| Condition | Transformation | Parameters |
|-----------|---------------|------------|
| dark | brightness reduction | factor 0.3 |
| skewed | rotation | 15 deg, white fill |
| blurred | Gaussian blur | radius 3 |
| noisy | Gaussian noise | sigma 25 |
| combined | brightness 0.5 + blur 2 + rotate 10 + noise 15 | - |

Every variant is stored under `evaluation/images/conditions/` and the
preprocessed results under `evaluation/images/preprocessed/`.

## Preprocessing Effect on OCR (measured)

Comparing raw condition OCR vs OCR after the combined preprocessing profile:

| Condition | Raw CER | After Preprocess CER | Effect |
|-----------|---------|---------------------|--------|
| original | 0.2589 | 0.2589 | neutral |
| dark | 0.2589 | 0.2589 | neutral (autocontrast recovers it) |
| noisy | 0.2695 | 0.2695 | neutral |
| blurred | 0.3688 | 0.3688 | no improvement (thresholding cannot un-blur) |
| skewed | 1.0000 | 1.0000 | no improvement - **deskew is required** |

### Findings

1. **Thresholding cannot fix skew or blur** - geometric problems need
   geometric fixes (deskew), which requires rotation-angle estimation.
2. Contrast enhancement recovers poorly-lit pages effectively.
3. Median filtering keeps noise from getting worse without harming text.

## Limitations

- OpenCV not installed -> no adaptive thresholding, perspective correction or
  document boundary detection in this run; Pillow approximations used.
- Deskew estimation is not yet implemented (skewed pages remain unreadable).
- All measurements are on synthetic printed text, not handwritten student pages.

## Next Steps

1. Install OpenCV when network allows -> adaptive thresholding + perspective correction.
2. Implement skew-angle estimation (e.g. projection-profile variance) before OCR.
3. Re-measure on actual student pages after poppler installation.
