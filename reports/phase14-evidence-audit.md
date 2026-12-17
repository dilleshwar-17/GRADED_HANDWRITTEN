# Phase 14 - Evidence Audit

**Date:** Fri Dec 11 2026  
**Purpose:** Audit every existing experimental artifact before trusting any metric.

## 1. Inventory of Evidence

| Artifact | Location | Type |
|----------|----------|------|
| grading_validation_results.json | evaluation/ | Raw metrics |
| ocr_validation_results.json | evaluation/ | Raw metrics |
| ground_truth_minimal.json | evaluation/ | Ground truth (INCOMPLETE) |
| workflow_execution_report.json | reports/ | Aggregated results |
| phase14_mcq_diagnosis.json | evaluation/ | New - full 50-student diagnosis |
| phase14_gap_decomposition.json | evaluation/ | New - teacher/auto gap |
| pdf_validation_results.json | evaluation/ | New - 50 PDF render run |
| phase14_skew_results.json | evaluation/ | New - skew experiment |
| phase14_acceptance_results.json | evaluation/ | New - acceptance run |
| rendered_pages/ | evaluation/ | 200 real page images |

## 2. Real Student Documents vs. Synthetic Images

| Metric | Source | Verdict |
|--------|--------|---------|
| MCQ exact agreement 26.0% | Student_MCQ.csv vs Teacher CSV | **REAL student data** (CSV answers, no OCR) |
| MCQ MAE 1.06/20 | same | **REAL** |
| Teacher MCQ total 569 | Teacher CSV | **REAL** |
| OCR CER 0.259 / 0.369 / 1.0 | generated printed-text image | **SYNTHETIC** image, real Tesseract engine |
| Deskew CER 1.000 -> 0.006 | generated printed-text image | **SYNTHETIC** text, real measurements |
| PDF page counts (200 pages) | 50 original student PDFs | **REAL student documents** |
| Acceptance pipeline run | 2 real student PDFs | **REAL student documents** |

**No metric in this project was measured on actual handwritten student answers yet.**
Handwriting CER is not computable without verified human transcriptions.

## 3. Student Coverage per Experiment

| Experiment | Students Included | Complete? |
|------------|------------------|-----------|
| MCQ grading validation | 50/50 | Yes |
| OCR condition test | 0 students (synthetic text) | N/A |
| PDF rendering | 50/50 PDFs, 200/200 pages | Yes |
| Skew experiment | 1 page of 1 student (plus synthetic) | Sample only |
| Acceptance test | 2 students | Sample only |

## 4. Student-to-Ground-Truth Mapping

The MCQ CSV uses raw IDs (`1101901###`) while the teacher CSV uses anonymised
IDs (`Student_1`...`Student_50`); the mapping is positional.

**Verified (new evidence):** comparing each student's recorded MCQ answers
with the teacher's recorded Q1-Q20 answers row-by-row gives
**988/1000 answers consistent (98.8%)**. Only 2 rows show <18/20 matches.

Conclusion: the positional mapping is **correct**, with a small chance of
individual transcription noise. It should still be formalised with an
explicit mapping file in future work.

## 5. Verification of Reported Agreement and MAE

Recomputed independently in `diagnose_mcq.py`:

| Metric | Reported | Recomputed | Match |
|--------|----------|------------|-------|
| Exact total agreement | 13/50 (26.0%) | 13/50 (26.0%) | ✅ |
| MAE per student | 1.06 | 1.06 | ✅ |
| Over-marked students | 8 | 8 | ✅ |
| Under-marked students | 29 | 29 | ✅ |

The reported numbers are arithmetically correct for the stated mapping.

## 6. Train/Test Leakage Check

| Risk | Status |
|------|--------|
| Teacher marks used as model input | ✅ None - grading uses answer key, teacher data only for evaluation |
| Corrected PDFs used for inference | ✅ None - `tests/test_dataset_mapping.py` statically enforces engines never reference them |
| Answer key leaked into OCR | ✅ None - OCR receives images only |
| Same student in train & eval | ✅ N/A - no model training was performed |

**No leakage found.**

## 7. Inconclusive Results (missing evidence)

| Claim | Status | Why |
|-------|--------|-----|
| Handwriting recognition accuracy | INCONCLUSIVE | No human transcriptions of the student sheets |
| Short-answer grading accuracy | INCONCLUSIVE | Needs OCR of handwriting + Vision |
| Vision AI recognition quality | INCONCLUSIVE | Key blocked (401 observed) |
| Indic handwriting support | UNKNOWN | Model never obtained |
| Full four-path grading comparison | INCOMPLETE | Only path A executed |

## 8. Invalid or Misleading Artifacts Found

| Artifact | Problem | Action |
|----------|---------|--------|
| ground_truth_minimal.json | **INVALID JSON** - contains a `/* comment */`, only 2 of the claimed 1750 entries | Flagged; superseded by full CSV-driven diagnosis |
| grading_validation_results.json | `api_key_configured: true` while `grading_mode: heuristic_fallback` - key is a placeholder | Documented; heuristic results are labelled correctly |

## 9. Conclusion

- The MCQ metrics are real, correctly computed, correctly mapped.
- The OCR/skew metrics are real but on synthetic text.
- PDF rendering is now validated on all 50 real student PDFs.
- Nothing measured so far says anything definitive about handwriting recognition accuracy - that remains the largest open evidence gap.
