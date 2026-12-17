# Benchmark Report

**Date:** Fri Dec 11 2026  
**Dataset:** 50 students, 35 questions (20 MCQ + 15 short answer), max 50 marks  
**Status:** PARTIAL - local methods only

## What Is Measured vs. Blocked

| Measurement | Status | Value / Reason |
|-------------|--------|----------------|
| MCQ auto-grading vs teacher totals | ✅ Measured | 26.0% exact agreement, MAE 1.06/20 |
| OCR CER (Tesseract, synthetic text) | ✅ Measured | 0.259 best, 1.0 worst (skew) |
| PDF page extraction | ❌ Blocked | poppler missing |
| Handwriting CER on student sheets | ❌ Not computable | no rendered pages / human transcriptions |
| Vision AI recognition (C) | ⛔ Blocked | API key |
| Vision direct grading (D) | ⛔ Blocked | API key |
| Indic document model (B) | ❌ Blocked | package gated |
| Short-answer auto-grading | ❌ Blocked | needs OCR + Vision |

## Resource Usage (this machine: Windows 11, 16 GB RAM, CPU-only)

| Operation | Approx. time |
|-----------|-------------|
| Tesseract OCR per page image | 1.2 - 4.9 s |
| SQLite write per job | < 50 ms |
| Full pipeline per submission (local-only methods) | 5 - 10 s |
| pytest suite (74 tests) | ~28 s |

Sequential processing was used throughout; memory stayed well within 16 GB
with no GPU requirement.

## Reliability

| Check | Result |
|-------|--------|
| Silent failures across all runs | 0 |
| API 500 errors during pilot tests | 0 |
| State-machine violations | 0 |
| Version-history gaps | 0 |

## Honest Limitations

- No handwritten recognition accuracy is claimed - only synthetic-text CER.
- No grading accuracy against question-level teacher ground truth - only totals.
- The full four-path grading comparison has not executed.
