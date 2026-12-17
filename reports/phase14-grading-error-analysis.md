# Phase 14 - Grading Error Analysis

**Date:** Fri Dec 11 2026  
**Question:** Why is MCQ exact agreement only 26.0% while MAE is 1.06/20?  
**Method:** Full 50-student decomposition (`diagnose_mcq.py`, `decompose_gap.py`).
The grading algorithm was **not** changed before this diagnosis.

## 1. Error Classification

| Category | Evidence | Count | Conclusion |
|----------|----------|-------|------------|
| Incorrect answer extraction | Answers read from the official MCQ CSV, no OCR | 0 | Not a factor |
| Incorrect answer-key mapping | 35 entries; 20 MCQ all in {A,B,C,D}; Q1-Q20 verified against CSV order | 0 | Not a factor |
| Incorrect student-to-teacher mapping | 988/1000 answers consistent (98.8%) | ~2 rows noisy | **Basically correct** |
| Incorrect MCQ interpretation | Exact option match is the standard MCQ rule | 0 | Not a factor |
| Incorrect grading logic | Auto correct (550) == teacher's own exact matches (550) | 0 | **Not a factor** |
| Incorrect total calculation | Teacher total (569) != teacher's own exact-match count (550) | 19 marks | **Teacher-side gap** |
| Missing / ambiguous data | 12 blank student answers, 1 non-ABCD answer | 13 items | Minor |

## 2. Key Evidence

For each student:

```
auto     = count(student answer == answer key)          -> 550 total
t_exact  = count(teacher-recorded answer == key)         -> 550 total
t_mark   = teacher's own MCQ mark                        -> 569 total
```

- The automated grader agrees **exactly** with the teacher's recorded answers
  (550 vs 550).
- The teacher's *marks* differ from their *own answers*: 29 students got +1 or
  more beyond exact matches, 8 students got less, 13 match exactly.

## 3. Student-Level Breakdown

| Group | Students | Interpretation |
|-------|----------|----------------|
| exact mark agreement | 13 | perfect |
| teacher lenient (+marks beyond exact match) | 29 | partial credit / manual interpretation |
| teacher strict (-marks below exact match) | 8 | deduction or tally error |

Examples (row: teacher mark vs exact matches): row 0 (12 vs 11), row 2
(11 vs 10), row 14 (5 vs 3), row 12 (19 vs 18).

## 4. Question-Level Breakdown

Where it is supported: with 12 blank student answers and 1 invalid option
out of 1000 items, the data quality of the answers themselves is high (98.7%
usable). Per-question false acceptance/rejection against the teacher is
**not computable**, because the teacher CSV stores the students' answers in
Q1-Q20, not whether the teacher judged each answer correct - that judgement
exists only as the aggregate MCQ mark.

## 5. Root Cause Conclusion

The 26% exact agreement is **not a defect in the grading logic**. It reflects
an **undocumented partial-credit / leniency policy** in the teacher's
aggregate marks (net +19 out of 20 possible... +19 marks across 50 students).

Rules followed:
- We did not invent a partial-credit policy to inflate agreement.
- We did not "fix" the grader to chase the teacher's tally.

## 6. Recommended Next Steps

1. Obtain the teacher's per-question marking decisions (not just totals) to
   distinguish partial credit from tally errors.
2. If partial credit is confirmed, define it explicitly in the examination
   rubric - then re-evaluate.
3. Keep strict-match grading as the auditable default; report the
   teacher-leniency gap alongside any accuracy number.
4. Short-answer grading needs OCR + (optionally) Vision AI before any
   agreement metric is meaningful.
