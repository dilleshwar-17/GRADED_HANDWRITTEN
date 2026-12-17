# Developer Guide

## Setup

```powershell
cd C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten
python -m pip install fastapi uvicorn sqlalchemy pydantic python-dotenv pytesseract pillow pdfminer.six openpyxl pandas pytest httpx streamlit
```

Environment (`.env`, never committed):
```
OPENAI_API_KEY=sk-...           # optional - Vision AI blocked without it
TESSDATA_PREFIX=C:\Program Files\Tesseract-OCR\tessdata
MAX_UPLOAD_BYTES=10485760
SESSION_HOURS=12
```

## Running

```powershell
uvicorn app.main:app --reload --port 8000    # API + /docs
streamlit run frontend/teacher_app.py        # Teacher UI
```

## Project Layout

```
app/            FastAPI app, models, schemas, auth, orchestrator/
engines/        tesseract.py (A), vision_ai.py (C/D), base.py
services/       grading.py
evaluation/     metrics.py, import/export scripts (never runtime deps)
frontend/       teacher_app.py (Streamlit)
tests/          pytest suite (74 tests)
docs/           architecture, API, schema, guides, methodology
reports/        audit, benchmark and validation reports
data/dataset/   evaluation fixture (read-only)
```

## Testing

```powershell
python -m pytest -q          # 74 tests
python -m pytest tests/test_auth.py -v
```

`pytest.ini` disables the hypothesis plugin because its native DLL is blocked
by application-control policy on this machine.

## Design Rules

1. **No dataset-specific logic** in `app/`, `engines/` or `services/`.
   CSV column names, filenames and IDs belong only in `evaluation/`.
2. **Ground truth never enters inference.** `tests/test_dataset_mapping.py`
   statically enforces that engines never reference teacher marks or
   corrected PDFs.
3. **Never overwrite.** Submissions are stored by content hash; grading runs
   and teacher revisions are append-only.
4. **No silent failures.** Engines always return structured output with an
   explicit `error`; stages record explicit failure states.
5. **Marks are clamped** to the configured maximum.
6. **Publication is explicit** - AI marks never auto-publish.
7. **Secrets never logged** - auth responses only return non-secret fields.

## Adding a New Question Type

1. Extend `ExaminationService._detect_question_type` (or store the type
   explicitly on the question).
2. Add grading handling in `services/grading.py`.
3. Add a test in `tests/test_grading.py`.
Unknown types must be flagged for review, never graded blindly.

## Adding a Recognition Engine

1. Subclass `engines.base.BaseEngine` (`process_image`, `engine_id`, `version`).
2. Return `EngineOutput` for every path - success *and* failure.
3. Register it in `PipelineStages._get_configured_approaches`.
4. Add a test capturing the no-crash/no-silent-failure contract.
