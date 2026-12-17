# Handwritten Answer-Sheet Evaluation Platform

An autonomous, reusable examination-evaluation platform for handwritten answer
sheets: FastAPI backend, explicit pipeline orchestration, multi-engine
recognition, rubric grading, teacher review/approval/publishing and student
result isolation.

The 50-student dataset in `data/dataset/` is an **evaluation fixture** - the
application contains no dataset-specific logic.

## Features

- Examination creation with questions, answer keys, rubrics, max marks, languages
- Student submission intake (TXT/PDF/PNG/JPG/JPEG) with hash-based immutable storage
- Autonomous pipeline: intake -> preprocessing -> recognition -> grading ->
  validation -> teacher review -> approval -> explicit publication
- Recognition engines: Tesseract (local), Vision AI (OpenAI, optional)
- Four grading paths: A (Tesseract->grade), B (doc model->grade, blocked),
  C (Vision->grade), D (image->direct Vision grade)
- Authentication (PBKDF2 hashed), roles, student-only result isolation
- Three-pass teacher review with append-only history
- Excel benchmark export, CER/WER/MAE/false-acceptance metrics
- 74 automated tests

## Quick Start

```powershell
python -m pip install fastapi uvicorn sqlalchemy pydantic python-dotenv pytesseract pillow pdfminer.six openpyxl pandas pytest httpx streamlit
uvicorn app.main:app --reload --port 8000
```

- API docs: http://127.0.0.1:8000/docs
- Teacher UI: `streamlit run frontend/teacher_app.py`
- Tests: `python -m pytest -q`

## Configuration (`.env`)

```
OPENAI_API_KEY=sk-...                           # optional (Vision AI blocked without it)
TESSDATA_PREFIX=C:\Program Files\Tesseract-OCR\tessdata
MAX_UPLOAD_BYTES=10485760
SESSION_HOURS=12
```

## Documentation

| Doc | Description |
|-----|-------------|
| `docs/architecture.md` | System design and layers |
| `docs/autonomous-pipeline-architecture.md` | Pipeline design |
| `docs/pipeline-state-machine.md` | State machine |
| `docs/api-documentation.md` | Generated API reference |
| `docs/database-schema.md` | Tables and fields |
| `docs/dataset-preparation.md` | Dataset facts and safety rules |
| `docs/experiment-methodology.md` | Benchmark methodology |
| `docs/model-installation-windows.md` | Windows install guide |
| `docs/user-guide-teacher.md` | Teacher guide |
| `docs/user-guide-student.md` | Student guide |
| `docs/developer-guide.md` | Developer guide |
| `docs/troubleshooting.md` | Common issues |

## Current Status (honest)

| Area | Status |
|------|--------|
| Pipeline orchestration + tests | ✅ Implemented and tested |
| Auth + student isolation | ✅ Implemented and tested (13 tests) |
| Tesseract OCR | ✅ Working (English only) |
| PDF rendering | ❌ Blocked - poppler not installed |
| Vision AI (C/D) | ⛔ Blocked - valid API key needed |
| Indic handwriting model (B) | ❌ Blocked - gated package |
| Student/admin frontend | ❌ Not built |
| Full 3-approach / 4-path comparison | ❌ Incomplete (1 approach executed) |

See `reports/` for the full audit, benchmark and validation reports.
