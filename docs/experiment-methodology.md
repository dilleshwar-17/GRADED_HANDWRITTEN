# Experiment Methodology

## Goal

Measure, separately and honestly, how well each recognition and grading
approach performs on handwritten answer sheets - and under which image
conditions - without conflating incompatible measurements.

## Factors

| Factor | Levels |
|--------|--------|
| Image condition | original, poor lighting, skew, blur, noise, combined |
| Preprocessing | none, contrast, denoise, threshold, combined |
| Recognition approach | A: Tesseract, B: Indic document model, C: Vision AI |
| Grading path | A: Tesseract->grade, B: doc model->grade, C: Vision->grade, D: image->Vision |

Approaches B, C and D are currently unavailable (B: gated package,
C/D: API key) and are reported as `blocked`, never as zero-accuracy failures.

## Metrics

### Recognition
- Character Error Rate (CER) - primary
- Word Error Rate (WER)
- Processing time (ms), failure rate, abstention rate

Implementation: `evaluation/metrics.py` (unit-tested in `tests/test_metrics.py`).

### Grading
- Mean Absolute Error (MAE) per student and per question
- Exact mark agreement (question-level and total)
- Over-marking / under-marking counts
- False acceptance rate (wrong answers that received marks) - safety critical
- False rejection rate (correct answers rejected)
- Human-review rate

## Procedure

1. Render answer pages to images (requires poppler; blocked in this
   environment - documented, not faked).
2. Create degraded variants from the original only (original preserved;
   hash of original and variant stored).
3. Run each available recognition approach with identical inputs.
4. Compute CER/WER against verified human transcriptions where they exist.
5. Grade with each available path using identical question, key, rubric and
   maximum marks.
6. Compare predicted marks to teacher marks - only for matched records.
7. Record exclusions transparently (no imputed metrics).

## Rules

- No metric is computed from mismatched or missing ground truth.
- The four-path grading comparison stays incomplete until all four paths
  have actually executed.
- Results are stored per condition; incompatible scripts/categories are
  never averaged into one misleading score.
