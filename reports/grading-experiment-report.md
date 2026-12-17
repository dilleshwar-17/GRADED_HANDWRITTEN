# Grading Experiment Report

**Date:** Fri Dec 11 2026  
**Scope:** Available grading paths on the 50-student dataset (MCQ section)

## Status by Grading Path

| Path | Process | Status |
|------|---------|--------|
| A | Tesseract transcription -> grading | ✅ Executed (heuristic grading; empty test transcriptions) |
| B | Document-model transcription -> grading | ❌ BLOCKED (no document model available) |
| C | Vision transcription -> grading | ⛔ BLOCKED PENDING API KEY (401) |
| D | Original image -> direct Vision grading | ⛔ BLOCKED PENDING API KEY (401) |

**The four-path comparison is not complete.** Only path A executed with real
output; C and D made real API calls that were rejected with 401, and B has no
model. No path is reported as validated when it did not run.

## Local Grading Validation (MCQ, 50 students)

Automatic grading: exact string match of the student's MCQ response against
the answer key (1 mark if equal, else 0), then compared with teacher marks.

| Metric | Value | Notes |
|--------|-------|-------|
| MCQ questions graded | 1000 | 50 students x 20 questions |
| Auto-marked correct | 550 | 55.0% of answers |
| Teacher MCQ totals | 569 | teacher-awarded MCQ marks |
| Exact total-score agreement | 13/50 (26.0%) | automated total == teacher total |
| Over-marking (students) | 8 | automated total > teacher |
| Under-marking (students) | 29 | automated total < teacher |
| MAE (per student total) | 1.06 marks | out of 20 |

### Interpretation

- Average agreement is high (MAE 1.06 of 20) but **exact** agreement is only
  26%, and under-marking dominates (29 vs 8 students). The answer key is
  strict: any answer differing by one option scores zero, while teachers may
  award partial credit - this is exactly the partial-credit disagreement the
  project must surface.
- Teacher Q1-Q20 columns contain the students' answers, not teacher-marked
  correctness, so question-level false acceptance/rejection cannot be
  computed from this CSV alone. It is reported as not available rather than
  invented.

## Safety Notes

- No teacher marks or corrected answers were given to any model.
- Marks are clamped to the question maximum.
- Heuristic grading is labelled as heuristic everywhere; it is never
  presented as LLM/Vision output.

## Short-Answer Section

Teacher marks exist for 566 short-answer items (mean 1.46 of 2). Automatic
grading of short answers requires OCR transcription of handwriting
(blocked: poppler) and/or Vision AI (blocked: API key), so it has **not**
been validated.

## Next Steps

1. Poppler + Vision key -> paths C and D with real transcriptions.
2. Partial-credit rubric per question -> re-evaluate disagreement.
3. Question-level teacher marks (not just totals) -> false acceptance analysis.
