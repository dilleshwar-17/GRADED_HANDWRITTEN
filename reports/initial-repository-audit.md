# Initial Repository Audit Report

**Date:** Fri Dec 11 2026  
**Project Root:** `C:\Users\srira\OneDrive\Desktop\aireadyschool\graded_handwritten`  
**Python Version:** 3.14.6  
**Environment:** Windows 11, 16 GB RAM, CPU-only

---

## 1. Repository Structure

### Top-Level Directories

| Directory | Purpose | Status |
|-----------|---------|--------|
| `app/` | FastAPI backend application | Implemented |
| `app/orchestrator/` | Autonomous pipeline orchestration layer | Implemented |
| `engines/` | Recognition engines (Tesseract, Vision AI) | Implemented |
| `services/` | Grading service | Implemented |
| `frontend/` | Streamlit teacher UI prototype | Partially implemented |
| `data/` | Dataset and processed data | Contains dataset |
| `data/dataset/` | 50-student validation dataset | Present |
| `docs/` | Architecture and design documents | Present |
| `reports/` | Evaluation and benchmark reports | Present |
| `evaluation/` | Evaluation scripts and results | Present |
| `storage/` | Original file storage | Present |

### Key Files

| File | Purpose | Status |
|------|---------|--------|
| `app/main.py` | FastAPI backend with API endpoints | Implemented (needs fixes) |
| `app/models.py` | SQLAlchemy database models | Implemented |
| `app/schemas.py` | Pydantic validation schemas | Implemented |
| `app/db.py` | Database connection/session | Implemented |
| `app/config.py` | Environment configuration | Implemented |
| `app/orchestrator/job_state.py` | Pipeline state machine | Implemented |
| `app/orchestrator/job_manager.py` | Job lifecycle management | Implemented (has bugs) |
| `app/orchestrator/pipeline_orchestrator.py` | Main pipeline coordinator | Implemented |
| `app/orchestrator/pipeline_stages.py` | Pipeline stage implementations | Implemented (has bugs) |
| `app/orchestrator/examination_service.py` | Examination CRUD + config | Implemented |
| `app/orchestrator/config_manager.py` | Configuration management | Implemented |
| `engines/tesseract.py` | Tesseract OCR engine (Approach A) | Implemented |
| `engines/vision_ai.py` | OpenAI Vision AI engine (Approach C/D) | Implemented |
| `engines/base.py` | Base engine class | Implemented |
| `services/grading.py` | Rubric-based grading service | Implemented |
| `frontend/teacher_app.py` | Streamlit teacher UI prototype | Partially implemented |

---

## 2. Existing Functionality (Implemented & Working)

### 2.1 Examination Management
- Create examination with title, description, languages, max_marks
- Add questions with question_number, text, answer_key, rubric, max_marks
- List and retrieve examinations

### 2.2 Student Submission
- Upload student answer sheets (PDF, PNG, JPG, JPEG)
- SHA256 hash-based deduplication
- Secure file storage in `storage/originals/`

### 2.3 Pipeline Orchestration
- Job state machine with 12 states (UPLOADED → VALIDATING → ... → PUBLISHED)
- Examination-level state aggregation (collective worst case)
- State transition validation
- Cancellation and resume support
- Safe reprocessing after configuration changes
- Version history preservation

### 2.4 Recognition Engines
- **Approach A (Tesseract OCR):** Working with English language pack
- **Approach B (IndicDocParser):** Documented as blocked (not on PyPI, HuggingFace gated)
- **Approach C (Vision AI Transcription):** Integrated but blocked without API key
- **Approach D (Direct Image Grading):** Integrated but blocked without API key

### 2.5 Grading
- Heuristic fallback grading (when no API key)
- OpenAI API-based grading (when key configured)
- Per-question grading with marks and explanations
- Maximum marks enforcement

### 2.6 Teacher Review
- TeacherRevision model for storing corrections
- Teacher can revise marks and transcription
- Revision history preserved

---

## 3. Known Defects & Issues

### 3.1 Critical Bugs

| # | Issue | Location | Impact | Severity |
|---|-------|----------|--------|----------|
| 1 | `job_manager.py` references `from app.models import Job as JobModel` but no `Job` model exists in `models.py` | `app/orchestrator/job_manager.py:99` | `get_job()` will crash | High |
| 2 | `main.py` submission endpoint runs grading synchronously, blocking the API call | `app/main.py:88-224` | API hangs on submission | High |
| 3 | `main.py` doesn't use the autonomous pipeline orchestrator; bypasses state machine | `app/main.py:88-224` | Bypasses proper pipeline | High |
| 4 | `main.py` doesn't check if OpenAI API key is configured before calling Vision AI | `app/main.py:171-214` | May crash or fail silently | High |
| 5 | `pipeline_stages.py:_count_pdf_pages()` is a placeholder returning 1 | `app/orchestrator/pipeline_stages.py:215-223` | Incorrect page counts | Medium |
| 6 | `pipeline_stages.py:_render_pdf_page()` can't actually render PDFs (no poppler) | `app/orchestrator/pipeline_stages.py:225-239` | PDF processing broken | High |
| 7 | `pipeline_stages.py:_detect_language()` tries all 5 languages even if not installed | `app/orchestrator/pipeline_stages.py:249-276` | Errors on unavailable languages | Medium |
| 8 | No authentication/authorization system | Throughout | No role-based access | High |

### 3.2 Missing Features

| # | Feature | Status |
|---|---------|--------|
| User authentication (login/password) | Not implemented |
| Role-based access control (teacher/student/admin) | Not implemented |
| Student dashboard (view only own results) | Not implemented |
| Administrator interface | Not implemented |
| PDF rendering (poppler) | Not available |
| Tesseract Indian language packs | Only English installed |
| OpenCV image processing | Not installed |
| Proper test suite | Ad-hoc scripts only |
| Dataset audit reports | Missing |
| Excel reporting with proper formatting | Partially implemented |

### 3.3 Environment Constraints

| Constraint | Impact |
|------------|--------|
| Poppler not installed | PDF-to-image conversion blocked |
| OpenAI API key not configured | Vision AI (Approach C/D) blocked |
| Only English Tesseract language pack | Multi-language OCR not available |
| OpenCV not installed (network blocked) | Advanced image processing unavailable |
| GitHub API blocked | Can't auto-download poppler |
| 16 GB RAM, CPU-only | Large model loading must be sequential |

---

## 4. Existing Tests

| Test File | Purpose | Status |
|-----------|---------|--------|
| `test_api.py` | FastAPI endpoint tests | Created but not run |
| `test_dataset.py` | Dataset structure test | Created but not run |
| `test_tesseract.py` | Tesseract engine test | Created but not run |
| `test_vision_ai.py` | Vision AI engine test | Created but not run |
| `test_ocr_validation.py` | OCR language pack validation | Run successfully |
| `test_grading_validation.py` | Grading validation against ground truth | Run successfully |
| `test_lang_codes.py` / `test_lang_codes2.py` | Language code verification | Run successfully |
| `test_teacher_student_workflow.py` | Teacher workflow test | Created but has bugs |
| `run_pilot_direct.py` / `run_pilot_final.py` / `run_pilot_phase3.py` | Pilot test scripts | Run successfully |
| `workflow_execution.py` / `workflow_final_report.py` | 10-step workflow | Created but has bugs |

---

## 5. Immediate Implementation Priorities

### Priority 1 — Fix Critical Bugs (Days 1-2)
1. Fix `job_manager.py` — remove reference to non-existent `Job` model
2. Fix `main.py` — integrate with pipeline orchestrator, make async, add API key check
3. Fix `pipeline_stages.py` — implement proper PDF page counting, fix language detection
4. Fix `test_teacher_student_workflow.py` — fix import errors

### Priority 2 — Authentication & Security (Days 3-4)
1. Add user registration/login with password hashing
2. Implement role-based access control (teacher/student/admin)
3. Add student result isolation (IDOR protection)
4. Add input validation and file type checking

### Priority 3 — PDF Rendering & Dataset Audit (Days 5-6)
1. Install poppler (manual download required)
2. Implement proper PDF page rendering using PyMuPDF or pdf2image
3. Create dataset audit reports
4. Verify dataset integrity

### Priority 4 — Frontend Integration (Days 7-8)
1. Connect Streamlit teacher app to FastAPI backend
2. Build student dashboard
3. Build administrator interface
4. Add Excel export functionality

### Priority 5 — Testing & Documentation (Days 9-10)
1. Create comprehensive test suite
2. Run Playwright E2E tests
3. Create all required reports
4. Create README and developer documentation

---

## 6. Files Created or Modified During This Audit

No files modified during audit. This is a read-only inspection.

---

## 7. Next Immediate Actions

1. Create `reports/dataset-audit.md` — inspect all dataset files
2. Create `reports/dataset-integrity.md` — verify dataset integrity
3. Fix `job_manager.py` — remove reference to non-existent `Job` model
4. Fix `main.py` — integrate with pipeline orchestrator
5. Install poppler (manual download required)
6. Run the 10-step workflow end-to-end

---

*Repository audit complete. All existing code has been inspected and documented.*