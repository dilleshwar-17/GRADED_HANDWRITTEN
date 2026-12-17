# Dataset Preparation

The supplied dataset at `data/dataset/` is an evaluation fixture. It is never
hardcoded into the application, and teacher ground truth never enters the
inference path.

## Dataset Layout

```
data/dataset/
  Student_Pdf/      50 original student answer-sheet PDFs (immutable inputs)
  Corrected_Pdf/    50 teacher-annotated PDFs (GROUND TRUTH ONLY - never model input)
  Question.txt      35 examination questions
  answerkey.txt     Correct answers (20 MCQ + 15 short answer)
  Student_MCQ.csv   Student MCQ responses (50 students)
  Teacher_manual_marks_Anonymized.csv  Teacher marks (50 students)
  file.txt          Auxiliary metadata
  README.md         Dataset documentation
```

## Facts Verified From the Files (not assumed)

| Property | Verified Value |
|----------|----------------|
| Students | 50 |
| Questions | 35 (20 MCQ, 15 short answer) |
| MCQ marks | 1 each (max 20) |
| Short-answer marks | 2 each (max 30) |
| Maximum total | 50 |
| Original PDFs | 50 (Student_1.pdf ... Student_50.pdf) |
| Corrected PDFs | 50 (same filenames) |
| Page counts | 2-6 pages (4pp: 40 students; 2pp: 4; 6pp: 4; 3pp: 1; 5pp: 1) |

## Safety Rules

1. Originals are read-only. All derivatives go to `evaluation/`, `reports/`
   or `data/processed/`.
2. `Corrected_Pdf/` contains teacher annotations, ticks and marks. It is
   permitted only for evaluation/comparison, never as OCR or grading input.
3. Teacher marks (`Teacher_manual_marks_Anonymized.csv`) are used only to
   compute benchmark metrics after predictions exist.
4. Student identities are already anonymised (`Student_N` / `Anonymous_N`).
5. File hashes are recorded before processing (see `reports/dataset-integrity.md`).

## Mapping Notes

- `Student_MCQ.csv` uses raw IDs (`1101901###`); the teacher CSV uses
  anonymised IDs (`Student_1`...`Student_50`). Mapping is positional
  (row order) and must be treated as fragile.
- Special values in the teacher CSV: `NC` (not corrected), `-`, `TRUE`,
  empty cells. They are preserved and handled explicitly, never silently
  converted.

## Loading Through the Application

There are no dataset-specific routes. PDFs are uploaded through the normal
`POST /api/submissions` intake workflow, exactly like any future examination.
Optional import adapters live in `evaluation/` and are not runtime
dependencies.
