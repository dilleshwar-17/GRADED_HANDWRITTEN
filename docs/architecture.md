# System Architecture

## Overview

A reusable, autonomous handwritten-examination evaluation platform. The
application is dataset-independent: any examination can be configured through
the API, and the supplied 50-student dataset is only an evaluation fixture.

## High-Level Diagram

```
+----------------+      +---------------------+      +----------------------+
|  Teacher UI    |----->|  FastAPI Backend    |----->|  Pipeline            |
| (Streamlit /   |      |  app/main.py        |      |  Orchestrator        |
|  web client)   |<-----|  + Auth (app/auth)  |<-----|  app/orchestrator/   |
+----------------+      +----------+----------+      +----------+-----------+
                                   |                            |
                                   v                            v
                        +----------------------+     +-----------------------+
                        |  SQLAlchemy + SQLite |     |  Recognition Engines  |
                        |  app/models.py       |     |  engines/tesseract.py |
                        |  app/db.py           |     |  engines/vision_ai.py |
                        +----------------------+     +-----------------------+
                                                                |
                                                        +-------v--------+
                                                        |  Grading       |
                                                        |  services/     |
                                                        |  grading.py    |
                                                        +----------------+
```

## Layers

### 1. API Layer (`app/main.py`)
- FastAPI application with examination, submission, review, publishing,
  authentication and student-result endpoints.
- Validates uploads (file type, size, non-empty), stores originals under
  content-hash filenames (never overwrites), and never auto-publishes.

### 2. Authentication & Authorization (`app/auth.py`)
- PBKDF2-HMAC-SHA256 password hashing (260k iterations, per-user salt).
- Opaque bearer tokens; only SHA-256 token hashes are stored server-side.
- Roles: `teacher`, `student`, `admin`.
- `ensure_own_student_record` prevents IDOR between students.

### 3. Orchestration (`app/orchestrator/`)
- `job_state.py` - explicit pipeline state machine
  (`SUB_UPLOADED -> SUB_VALIDATING -> ... -> SUB_PUBLISHED`) with a separate
  examination-level aggregation state.
- `job_manager.py` - job lifecycle, resume, cancel, safe reprocessing;
  keeps version history and never overwrites previous runs.
- `pipeline_stages.py` - preprocessing, recognition, grading, validation,
  teacher review, approval and publishing stages.
- `examination_service.py` / `config_manager.py` - per-examination
  configuration so no examination-specific logic is hardcoded.

### 4. Recognition Engines (`engines/`)
- `tesseract.py` - Approach A, local OCR (CPU). Resolves the tessdata
  directory by validating candidates that actually contain `.traineddata`.
- `vision_ai.py` - Approach C (transcription) and D (direct-image grading)
  through the OpenAI Vision API. Fully integrated but requires a valid key;
  without one it reports an explicit error and never fabricates output.

### 5. Grading (`services/grading.py`)
- Rubric-based grading. With a valid API key it calls the LLM; otherwise it
  uses a clearly-labelled heuristic fallback. Marks are always clamped to the
  configured maximum.

### 6. Data Layer (`app/models.py`, `app/db.py`)
- SQLAlchemy models: `Examination`, `Question`, `Submission`, `GradingRun`,
  `TeacherRevision`, `User`, `AuthSession`.
- SQLite for development; the schema is PostgreSQL-ready.

### 7. Evaluation (`evaluation/`)
- Pure metric functions (`metrics.py`: CER, WER, MAE, MAPE, mark agreement,
  false acceptance/rejection rates).
- Dataset importers and benchmark exporters. Ground truth is used ONLY here,
  never inside the inference path.

## Data Flow for One Submission

1. Teacher creates an examination (questions, answer keys, rubrics).
2. Student answer sheet is uploaded -> validated -> original stored by hash.
3. Pipeline job created in `SUB_UPLOADED`.
4. Preprocessing (page counting; PDF rendering requires poppler).
5. Recognition: Tesseract (always), Vision AI (if key configured).
6. Grading per approach with maximum-marks clamping.
7. Automated validation flags uncertain results.
8. Teacher reviews, corrects, approves (three-pass history preserved).
9. Teacher explicitly publishes.
10. Student authenticates and sees only their own published results.

## Non-Negotiable Guarantees

| Guarantee | Implementation |
|-----------|----------------|
| No hardcoded dataset logic | All parameters stored per examination |
| No automatic publication | `/publish` endpoint is an explicit action |
| No overwritten originals | Content-hash filenames; write only if absent |
| No lost grading runs | Append-only `grading_runs` + version history |
| No silent failures | Every stage records explicit error states |
| No marks above maximum | Clamped in grading service |
| No cross-student leakage | Server-side session identity + published-only filter |
| No ground truth in inference | Teacher data lives only in evaluation modules |
| No scripts required of teachers | Full HTTP workflow |
