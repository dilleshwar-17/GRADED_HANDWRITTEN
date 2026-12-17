# Teacher User Guide

## Starting the Application

```powershell
uvicorn app.main:app --reload --port 8000
```

Open http://127.0.0.1:8000/docs for the interactive API, or the Streamlit UI:

```powershell
streamlit run frontend/teacher_app.py
```

## 1. Create Your Account

`POST /api/auth/register` with `username`, `password` (min 8 chars),
`role=teacher`. Then `POST /api/auth/login` to receive a bearer token.
Include it as `Authorization: Bearer <token>` on later requests.

## 2. Create an Examination

`POST /api/examinations` with:

```json
{
  "title": "Data Science Midterm",
  "description": "Part I MCQ, Part II short answer",
  "languages": ["eng"],
  "max_marks": 50,
  "questions": [
    {
      "question_number": 1,
      "text": "Which is an assumption of Linear Regression?",
      "answer_key": "B",
      "max_marks": 1,
      "rubric": "1 mark for the correct option"
    }
  ]
}
```

Upload every question with its answer key, rubric and maximum marks. The same
pipeline handles any number of examinations - nothing is dataset-specific.

## 3. Upload Student Answer Sheets

`POST /api/submissions` (multipart form):
- `examination_id` - your examination
- `student_id` - anonymous student identifier
- `file` - PDF, PNG, JPG or JPEG (max 10 MB)

The original is stored immutably under its content hash. The autonomous
pipeline starts immediately: validation -> preprocessing -> recognition ->
grading -> automated checks.

**Note:** PDF rendering requires poppler. Until it is installed, upload PNG/
JPG/JPEG page images instead.

## 4. Monitor Processing

`GET /api/jobs/submission_<id>` shows state, step, progress, errors and the
version history. `GET /api/examinations/<id>/progress` gives the overall
examination state.

## 5. Review and Correct

Review the grading runs:

`GET /api/submissions/<id>/runs`

Correct a run (this appends a revision - the original is preserved):

`POST /api/revisions` with `grading_run_id`, `revised_marks`,
`revised_transcription`, `correction_notes`.

Three review passes are supported; every pass is stored separately and
nothing is ever overwritten.

## 6. Approve and Publish

1. `POST /api/submissions/<id>/approve` - approve after review
2. `POST /api/submissions/<id>/publish` - explicit publish action

AI marks are never published automatically. Students can only see results
after you publish them.

## 7. Reports

Use `evaluation/export_benchmark.py` to generate the Excel workbook
(student results, question-wise marks, recognition comparison, grading
comparison, error analysis, false acceptance, model performance, timing,
teacher corrections).
