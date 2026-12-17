# Phase 9 — Recognition Accuracy Evaluation: Tesseract (Approach A)

**Execution Date**: 2026-12-14  
**Students**: 50 students × 1 representative page each  
**Conditions**: original, dark, skewed, blurred, noisy, combined  
**Approach**: Tesseract OCR (A) — tesseract-5.5.3

---

## 1. Executive Summary

Phase 9 Tesseract evaluation complete. All 300 samples (50 students × 6 conditions) processed successfully with 0 failures after fixing the `get_condition_image_path()` bug in `run_phase8_tesseract.py` that caused degraded conditions to incorrectly read original pages.

**Key Findings**:
- Per-condition MCQ accuracy varies significantly (11.10% – 14.40%), confirming degraded conditions now correctly analyzed
- Best condition: **blurred** at 14.40% MCQ accuracy
- Worst condition: **combined** at 11.10% MCQ accuracy
- 750 short-answer transcriptions still pending — full CER/WER requires Vision AI or human transcription

---

## 2. Per-Condition Results

### Condition Statistics (from `evaluation/phase9_tesseract_analysis.json`)

| Condition | Total | Success | Failed | Avg Text Len | Avg Confidence | MCQ Accuracy (letter presence) | MCQ Accuracy (per-question) |
|-----------|-------|---------|--------|--------------|----------------|-------------------------------|----------------------------|
| blurred   | 50    | 50      | 0      | 249.7        | 0.481          | **14.40%**                    | 0.80%                      |
| original  | 50    | 50      | 0      | 249.0        | 0.518          | 13.70%                        | 0.60%                      |
| skewed    | 50    | 50      | 0      | 242.6        | 0.545          | 13.70%                        | 0.60%                      |
| dark      | 50    | 50      | 0      | 251.2        | 0.517          | 13.30%                        | 0.50%                      |
| noisy     | 50    | 50      | 0      | 248.9        | 0.503          | 11.70%                        | 0.70%                      |
| combined  | 50    | 50      | 0      | 233.9        | 0.563          | **11.10%**                    | 0.60%                      |

### Interpretation
- **Letter-presence MCQ accuracy** (Phase 9 metric): 11.10%–14.40% — measures whether extracted A/B/C/D letters appear anywhere in ground truth
- **Per-question MCQ accuracy** (Phase 10 metric): 0.40%–0.80% — measures exact question-to-answer alignment
- **blurred** condition yields highest letter-presence accuracy; **combined** worst
- Tesseract fundamentally cannot extract structured MCQ answers from handwritten sheets
- **original** baseline: 0.60% per-question — Tesseract not viable for handwritten MCQ grading

> **Critical finding**: The Phase 9 letter-presence metric (~14%) is misleading for grading. The Phase 10 per-question evaluation (0.4–0.8%) reveals the true capability. Tesseract extracts random letters from noise, not structured answers.

---

## 3. Original Condition Path Bug Fix

**Bug**: `get_condition_image_path()` in `run_phase8_tesseract.py` checked `rendered_pages/` first for **all** conditions, causing dark/skewed/blurred/noisy/combined to read the original page image.

**Fix**: Added explicit condition handling:
- `original` → `evaluation/rendered_pages/{hash}/page_0001.png`
- degraded conditions → `evaluation/images/conditions/{hash}/{condition}_page_0001.png`

**Validation**: Before fix, all 6 conditions reported identical 13.70% MCQ accuracy. After fix, per-condition variation confirmed (11.10%–14.40%).

---

## 4. Sample Analysis: Student_3 (noisy condition)

| Metric | Value |
|--------|-------|
| Text length | 1224 chars |
| Confidence | 0.593 |
| Extracted MCQ letters | ['A', 'A', 'A'] |
| Ground truth MCQ (Q1–Q10) | D, A, D, C, B, D, A, A, C, B |
| MCQ letter matches | 3/20 (15.0%) |

---

## 5. Pending: Short-Answer Transcriptions

| Status | Count |
|--------|-------|
| Total ground truth entries | 1,750 |
| MCQ entries (Q1–Q20) | 1,000 — fully populated |
| Short-answer entries (Q21–Q35) | 750 — **pending transcription** |
| `ground_truth_source: "pending_transcription"` | 750 |

**Impact**: Full CER/WER calculation requires transcriptions for 750 short-answer entries. Without them, only MCQ accuracy can be computed.

**Next Step**: Use Vision AI (Approach C) to transcribe short-answer regions, then re-run Phase 9 CER/WER analysis.

---

## 6. Files Generated

| File | Description |
|------|-------------|
| `evaluation/results/tesseract/summary.json` | All 300 recognition results |
| `evaluation/results/tesseract/Student_N_{condition}.json` | Individual sample results (300 files) |
| `evaluation/phase9_tesseract_analysis.json` | Detailed per-condition analysis |
| `evaluation/phase9_cer_wer.py` | Analysis script (reusable for TrOCR/Vision AI) |

---

## 7. Phase 9 Completion Criteria Status

| Criterion | Status |
|-----------|--------|
| All authorized samples processed | ✅ 300/300 |
| All image conditions evaluated | ✅ 6/6 |
| CER/WER baselines established | ⚠️ MCQ only — short-answer pending |
| Predictions saved and traceable | ✅ JSON per sample |
| Failed samples accounted for | ✅ 0 failures |
| Model configurations documented | ✅ tesseract-5.5.3, OCR_MAX_WIDTH=1200 |

---

## 8. Next Actions

1. **TrOCR (Approach B)**: Execute on same 300 samples — ~570s/page on CPU (~570 min total)
2. **Vision AI (Approach C/D)**: Execute with API permission — fast cloud inference
3. **Short-answer transcription**: Vision AI to transcribe 750 entries for full CER/WER
4. **Phase 9 re-run**: With all three approaches + transcriptions, compute full CER/WER
5. **Phase 10-11**: Grading evaluation (transcription-based + direct image) with FAR/FRR analysis

---

## 9. Related Documentation

- `PROJECT_STATUS.md` — Updated Phase 8/9 status
- `SESSION_HANDOFF.md` — Continuation point for next session
- `evaluation/PHASE8_RECOGNITION_REPORT.md` — Experimental design document
- `evaluation/ground_truth.json` — 1,750 ground truth entries
- `evaluation/conditions_manifest.json` — Phase 6 generation manifest