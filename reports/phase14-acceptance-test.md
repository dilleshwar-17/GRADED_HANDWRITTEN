# Phase 14 - Controlled Acceptance Test

**Date:** Fri Dec 11 2026  
**Script:** `acceptance_test.py` -> `evaluation/phase14_acceptance_results.json`  
**Inputs:** 2 real original student PDFs (Student_1, Student_2) through the
normal FastAPI intake workflow. Corrected PDFs and teacher marks were never
sent to any model.

## Result: 21/21 checks passed

## 1. Execution Log (actual)

| # | Check | Result |
|---|-------|--------|
| 1 | Teacher registration | PASS |
| 2 | Student accounts created (2) | PASS |
| 3 | Examination created via API | PASS (id recorded) |
| 4 | Both real PDFs accepted | PASS - Student_1: 97 s, Student_2: 82 s |
| 5 | Invalid file type rejected (.exe) | PASS - HTTP 415 |
| 6 | Student_1 original PDF unchanged (SHA-256) | PASS |
| 7 | Student_2 original PDF unchanged | PASS |
| 8 | Student_1 pipeline state | PASS - SUB_VALIDATING_RESULTS / review_complete |
| 9 | Student_1 artifacts persisted | PASS |
| 10 | Student_2 pipeline state | PASS - SUB_VALIDATING_RESULTS / review_complete |
| 11 | Student_2 artifacts persisted | PASS |
| 12 | Teacher revision accepted | PASS (after fix - see below) |
| 13 | Revision preserved (history kept) | PASS |
| 14 | Student_1 unpublished before action | PASS |
| 15 | Student_2 unpublished before action | PASS |
| 16 | Student_1 explicit publish | PASS |
| 17 | Student_2 stays unpublished | PASS |
| 18 | Student_1 sees own published result | PASS |
| 19 | Student_2 cannot see Student_1's result | PASS |
| 20 | Student_2 sees no unpublished result | PASS |
| 21 | Anonymous request rejected (401) | PASS |

## 2. Defect Found and Fixed During the Test

**Grading artifact persistence**: pipeline outputs lived only in the in-memory
job record, so `/api/submissions/{id}/runs` returned nothing and the teacher
had nothing to review.

**Fix:** `_persist_pipeline_runs()` in `app/main.py` now writes one
`grading_runs` row per approach (A: Tesseract, C: Vision AI, D: direct image)
with the real outcome - marks, transcription, confidence, timing, error, and
an explicit `blocked_pending_api_key` state where applicable. Append-only;
nothing is overwritten.

After the fix the acceptance test passed 21/21.

## 3. Pipeline State Transitions Observed

Per submission, via update_job_state:
`SUB_UPLOADED -> SUB_VALIDATING -> SUB_PREPROCESSING -> SUB_RECOGNITION ->
SUB_GRADING -> SUB_VALIDATING_RESULTS -> SUB_REVIEW_REQUIRED (review_complete)`

Teacher actions then drive `SUB_APPROVED` and `SUB_PUBLISHED`; these are
separate explicit API calls and never happen automatically.

## 4. Recognition and Grading Artifacts

- Per-page OCR records (page number, text length, confidence, time, error)
  are kept inside the approach-A record and combined into one entry.
- Vision AI records are `blocked_pending_api_key` (no fabricated output).
- Direct-image grading records the same blocked state without marks.

## 5. What Was Not Verified

| Item | Reason |
|------|--------|
| Actual marks accuracy | Tesseract reads little handwriting; no human transcriptions |
| Vision AI success path | API key blocked (401 observed earlier) |
| Student login UI | Only the API was tested; no frontend exists |
| Excel export with these runs | The exporter exists; not re-run in this test |
| Recovery from a crashed process | Jobs are in-memory; a process crash loses the job record (DB rows persist) |

## 6. Honest Assessment

The workflow itself - intake, validation, orchestration, persistence, review,
approval, publication, isolation - is verified end-to-end on real documents.
The remaining gap is accuracy: handwriting recognition quality, which needs
better HTR models and human transcriptions before it can be measured.
