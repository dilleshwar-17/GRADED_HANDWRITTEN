# Autonomous Pipeline Architecture

## Overview

This document describes the autonomous examination evaluation pipeline for the Handwritten Answer Sheet Evaluation System. The pipeline processes student answer sheets from upload through to published results without requiring manual developer intervention.

## 1. System High-Level Design

### 1.1 Core Philosophy

- **Examination-Centric**: The system centers on the Examination entity, not on individual students or files.
- **Configuration-Driven**: All processing parameters, model choices, and workflow rules are stored per-examination, not hardcoded.
- **Autonomous Pipeline**: Once an examination is uploaded, the system automatically executes the full pipeline without requiring the teacher to run scripts or configure steps.
- **Non-Destructive**: Original uploads are never overwritten. Previous grading runs are preserved with version history.
- **No Hardcoded Dataset Logic**: The 50-student dataset is purely a validation fixture. The pipeline imports through the same normal intake workflow as any examination.

### 1.2 Core Components

```
+---------------------+       +---------------------+       +---------------------+
|  Examination Service|------>|  Pipeline Orchestrator|------>|  Recognition Engines|
+---------------------+       +---------------------+       +---------------------+
         ^                              ^                                  ^
         |                              |                                  |
         |                              |                                  v
         |                              |                            Processing Jobs
         |                              +---------------------------->|  Job State Machine|
         |                                          |  (UPLOADED→...→PUBLISHED)|
         v                                              v
    +------------+                      +----------------------+
    | Teacher UI   |                      |  Export & Reporting  |
    +------------+                      +----------------------+
```

### 1.2.1 Examination Service

Manages Examination entities with:
- Title, subject, description
- Questions with answer keys and rubrics
- Maximum marks per question and total
- Supported languages per examination
- Publishing policies
- Versioned question papers

### 1.2.2 Pipeline Orchestrator

The central coordinator that:
- Creates and tracks processing jobs
- Executes stages in correct order
- Supports multiple student submissions
- Resumes interrupted jobs where safe
- Retries transient failures
- Prevents duplicate processing
- Records stage status and errors
- Supports cancellation
- Maintains processing history
- Allows safe reprocessing after configuration changes
- Does NOT overwrite previous model/grading runs

### 1.2.3 Job State Machine

```
UPLOADED → VALIDATING → PREPROCESSING → RECOGNITION → GRADING → 
VALIDATING_RESULTS → REVIEW_REQUIRED → APPROVED → PUBLISHED
```

Individual submissions may have different states. The entire examination is NOT marked failed because one student's document fails.

### 1.2.4 Job States Detail

| State | Description |
|-------|-------------|
| UPLOADED | Files received, awaiting validation |
| VALIDATING | Document validation, duplicate checking, consent verification |
| PREPROCESSING | PDF rendering, skew correction, noise reduction, layout detection |
| RECOGNITION | Running all configured recognition approaches (A, B, C) |
| GRADING | Rubric-based grading for each approach (transcription + direct image) |
| VALIDATING_RESULTS | Automated validation checks, flagging uncertain cases |
| REVIEW_REQUIRED | Teacher review dashboard available |
| APPROVED | Teacher has approved all student results |
| PUBLISHED | Results published; authenticated students can view own results only |

## 3. Processing Pipeline Stages

### Stage 1 — Examination Intake

**Teacher actions:**
1. Creates examination with title, subject, questions, answer key, rubric
2. Uploads question paper, answer key, rubric files
3. Uploads student answer sheets (PDF, PNG, JPG, JPEG)
4. Optionally uploads student roster or mapping file

**System actions:**
1. Validates documents (PDF validity, answer key format, rubric structure)
2. Creates unique Examination and Student Submission records
3. Identifies document type and page count
4. Checks for duplicate uploads (same file hash)
5. Records consent and processing permissions
6. Moves to VALIDATING state

### Stage 2 — Automatic Document Understanding

**Automatically performed (no teacher input):**

1. **PDF Rendering**: Render each PDF page as image (using available rendering library)
2. **Orientation Detection**: Detect skew/rotation; apply correction
3. **Image Quality Analysis**: Assess brightness, contrast, blur, noise
4. **Preprocessing**: Improve contrast, reduce noise where appropriate
5. **Layout Detection**: Identify page structure (headers, tables, question regions)
6. **Question Region Identification**: Locate where each question's answer appears
7. **Answer Region Association**: Associate detected regions with question numbers
8. **Language Detection**: Identify script/language where possible (Tamil, Bengali, Devanagari, Telugu, English)

**Uncertainty handling:**
- If automatic extraction is uncertain, mark for teacher review
- Preserve original page coordinates for all extracted text
- Never silently assume correct identification

### Stage 3 — Autonomous Recognition Comparison

**Runs automatically for every student:**

**Approach A — Tesseract OCR:**
- Detect installed language packs for the examination
- Run OCR with examination-configured languages
- Record: transcription, confidence_score, processing_time_ms, language, error
- If language detection uncertain, try multiple language combinations

**Approach B — Handwriting-Aware Document Model:**
- Check if IndicDocParser/IndicOCR is available
- If available: run layout detection + block-level OCR
- If not available: mark as BLOCKED; document reason
- Record: transcription, confidence, processing_time, language, error

**Approach C — OpenAI Vision AI:**
- Run Vision AI on original page or answer crop
- Do NOT require OCR transcription as input
- Configure examination to use: gpt-4o-mini, gpt-4o, etc.
- Store: prompts, model versions for reproducibility
- Handle: API errors, rate limits, timeouts, cost tracking
- API keys in examination environment variables only

**Autonomous management:**
- System manages model availability automatically
- Sequential execution (one page at a time for CPU/16GB RAM safety)
- Failures: retry transient failures; mark persistent failures
- Resource limits: never load multiple large models simultaneously
- Store every model output independently (no silent substitutions)

**Output schema per approach per student:**
```
student_id, page_number, question_id, transcription, confidence, 
model_name, model_version, language, processing_time, status, error
```

### Stage 4 — Autonomous Grading

**For every identified answer:**

1. Retrieve the corresponding question from the examination
2. Retrieve the official answer key
3. Retrieve the applicable rubric
4. Evaluate using each available transcription-based grading path:
   - Method A: Tesseract transcription → grading (via OpenAI or heuristic)
   - Method B: Document-model transcription → grading
   - Method C: Vision AI transcription → grading
5. Run direct-image grading independently through Vision AI:
   - Send original student answer image directly to Vision AI
   - Question, answer key, rubric, maximum marks provided
   - Output stored separately, NOT dependent on OCR transcription
6. Store: marks, explanations, evidence, model metadata, confidence/uncertainty

**Critical constraints:**
- Direct-image path must NOT depend on OCR transcription from another approach
- System must NOT invent missing rubrics or award marks without evidence
- If rubric is missing for a question: flag for teacher; do not auto-award
- Marks must not exceed maximum marks for any question or total

### Stage 5 — Automated Validation

**Implement automated checks:**

- Missing answers (questions with no detected transcription)
- Unrecognised question numbers (detected regions not matching exam questions)
- Duplicate answers (same region detected for multiple questions)
- Unreadable handwriting (confidence below threshold)
- Inconsistent question mappings (same region mapped to different questions)
- Marks exceeding maximum marks
- Missing grading outputs (engine failed or returned error)
- Disagreement between grading approaches (e.g., Tesseract gives 80 marks, Vision gives 40)
- Uncertain or low-quality recognition (confidence below threshold)
- Suspiciously high scores on incorrect answers

**Automatic flagging:**
- uncertain cases flagged for human review
- Never silently accept low-confidence or contradictory results as final
- Flagged cases appear in teacher review dashboard

### Stage 6 — Teacher Review

**One central review dashboard displaying for each student:**

- Student submission information
- Original answer image
- Extracted answer (with page coordinates)
- Recognition results from ALL approaches (A, B, C)
- Marks from each grading path
- Grading explanations/evidence
- Disagreement indicators (where approaches differ)
- Suggested final marks

**Teacher actions:**
- Correct transcription (edit extracted text)
- Correct marks (adjust awarded marks)
- Add comments/notes
- Approve individual answers
- Approve complete student result
- Reject and reprocess

**Three-pass review history:**
- Pass 1: Initial grading
- Pass 2: Teacher corrections
- Pass 3: Final approval
- Version history preserved for all outputs
- Audit records: who made which change, when, why

### Stage 7 — Results and Analytics

**Automatically generated:**

- Student-wise marks (per student, per question)
- Question-wise marks (across all students)
- Total scores per student
- Model comparison (A vs B vs C vs D)
- Error analysis (types and frequencies)
- False acceptance analysis
- Processing statistics (time per stage, success rates)
- Excel reports (10 sheets as specified)
- Teacher dashboards (role-based view)

**Database as source of truth:**
- All processing results stored in database
- Analytics queries against database, not recomputed from raw files

### Stage 8 — Publishing

**Results must remain unpublished until teacher explicitly clicks Publish.**

**After publication:**
- Authenticated students can view ONLY their own results
- Teachers can view the complete examination
- Published results retain their approval and audit history
- No automatic re-publishing on configuration changes
- Audit trail: who published, when, and what was published

## 4. Reusable Configuration

### Per-Examination Configuration Store

Each examination stores:

| Field | Type | Description |
|-------|------|-------------|
| title | string | Examination title |
| subject | string | Subject area |
| questions[] | array | Question definitions |
| answer_key | object | Correct answers per question |
| max_marks | integer | Total maximum marks |
| rubric | object | Marking rubric details |
| supported_languages[] | array | Tesseract language codes |
| recognition_config | object | Engine configuration per approach |
| grading_config | object | Grading parameters |
| review_policy | object | Review requirements |
| publishing_policy | object | Publication rules |

### Question Definition

```json
{
  "id": "Q1",
  "type": "MCQ" | "Short_Answer" | "Essay" | "[custom]",
  "prompt": "Which of the following is...",
  "answer_key": "B",  // MCQ option or text for short answer
  "max_marks": 1,  // or 2 for short answer
  "rubric": "text description of marking criteria",
  "partial_credit": true/false  // whether partial credit allowed
}
```

### Supported Types Initially

- **MCQ**: Multiple Choice Questions (1 mark each)
- **Short_Answer**: Brief written response (2 marks each)

### Extensible Schema

Design the schema so additional question types can be added later without breaking existing functionality. Use a `type` field and handle unknown types gracefully (flag for review, do not process automatically).

### Configuration Inheritance

New examinations can inherit configuration from templates, with overrides:
- Default language: English
- Default recognition: Tesseract only
- Default grading: transcription-based only
- Add Vision AI configuration optionally

## 5. Dataset as Validation Fixture

### Dataset Directory Usage

```
graded_handwritten/data/dataset/
```

The dataset is used SOLELY for testing and validation of the autonomous pipeline.

**Importation**: The 50-student dataset is imported through the SAME normal intake workflow used for ANY future examination.

**No Special Routines**: There are NO special hardcoded processing routes for these 50 PDFs.

**Import Adapters**: CSV importers (Student_MCQ.csv, Teacher_manual_marks_Anonymized.csv) are implemented as optional, reusable import adapters — not mandatory runtime dependencies.

**Ground Truth Only**: The teacher marks and student MCQ CSV are used ONLY as evaluation ground truth, NOT as model inputs or processing shortcuts.

**Corrected PDF Inspection**: Before testing, inspect Corrected_Pdf to understand what they contain (teacher annotations, corrections, marks). Do NOT automatically treat them as student source material.

**No Leakage**: Teacher ground truth, corrected answers, and grading annotations MUST NOT leak into model inference or processing pipeline steps.

### Validation Workflow

1. Upload dataset PDFs through the standard examination creation interface
2. Pipeline processes them identically to any other examination
3. Results compared against the known ground truth (for validation only)
4. No special code paths for dataset files

## 6. Autonomous Pipeline Testing

### Pilot Test Workflow

**First run a small pilot using the standard upload workflow:**

1. **Upload**: Teacher creates examination, uploads question paper, answer key, rubric, student PDFs
2. **Document Processing**: System automatically renders, preprocesses, detects layout
3. **Recognition**: All configured engines run automatically
4. **Grading**: All grading paths execute independently
5. **Automated Validation**: System runs checks, flags uncertain cases
6. **Teacher Review**: Dashboard available; teacher corrects/approves
7. **Three-Pass History**: Pass 1 (initial), Pass 2 (corrections), Pass 3 (approval)
8. **Excel Generation**: 10-worksheet report generated
9. **Approval**: Teacher approves results
10. **Publishing**: Teacher clicks Publish
11. **Student Dashboard**: Authenticated students view only their own results

**After pilot works, run complete 50-student test dataset.**

**Success Criterion**: A teacher can initiate an examination and the system takes it through the entire workflow without manual developer intervention.

### Validation Checklist

- [ ] Upload and document processing
- [ ] Recognition engine execution (all configured approaches)
- [ ] Grading pipeline execution (all paths)
- [ ] Automated validation checks
- [ ] Teacher review dashboard functionality
- [ ] Three-pass review history
- [ ] Excel report generation (10 worksheets)
- [ ] Approval workflow
- [ ] Publishing and student dashboard access

### Full 50-Student Test

After pilot validates, process all 50 students from the dataset through the autonomous pipeline. Compare results against known ground truth (for validation purposes only, not for model training).

## 6. Non-Negotiable Requirements

- [x] No hardcoded dataset-specific logic
- [x] No fabricated accuracy metrics
- [x] No automatic publication
- [x] No overwriting original uploads
- [x] No loss of previous grading runs (versioned storage)
- [x] No silent failures (all errors recorded and displayed)
- [x] No grading beyond maximum marks (enforced validation)
- [x] No leaking one student's results to another (RLS/isolation)
- [x] No use of teacher ground truth during model inference
- [x] No requirement for teacher to execute scripts or operate individual models

## 6. Immediate Implementation Task

### Create Architecture Documents

1. **docs/autonomous-pipeline-architecture.md** — Complete (being written)
2. **docs/pipeline-state-machine.md** — State machine design
3. **docs/implementation-status.md** — Updated status

### Implement the Orchestration Layer

Create `app/orchestrator/` directory with:

```
orchestrator/
├── __init__.py
├── job_state.py        # State machine and job tracking
├── examination_service.py  # Examination CRUD + configuration
│   ├── schemas.py      # Pydantic models for examination config
│   └── services.py     # Examination creation, upload handling
├── pipeline_stages.py  # Stage: intake, preprocessing, recognition, grading, validation
├── job_manager.py      # Job creation, tracking, cancellation, resume
├── job_status.py       # API endpoints for job status
└── config_manager.py   # Per-examination configuration management
```

### Connect Existing Services

Connect the already-implemented services to the orchestrator:

- **Document Services** (app/, engines/tesseract.py, pdf rendering) → Stage 2
- **Recognition Engines** (engines/tesseract.py, engines/vision_ai.py) → Stage 3
- **Grading Service** (services/grading.py) → Stage 4
- **Teacher UI** (frontend/teacher_app.py) → Stage 6
- **Export Services** (reports/) → Stage 7

### Test the Complete Workflow

**Pilot Test Sequence:**

1. Upload: Create examination + upload student PDFs through web interface
2. Validate: System validates and moves to VALIDATING state
3. Preprocess: PDFs rendered, preprocessed (within constraints)
4. Recognize: All engines run automatically
5. Grade: All grading paths execute
6. Validate Results: Automated checks, flag uncertain cases
7. Review: Teacher dashboard available; teacher corrects/approves
8. Three-Pass History: Pass 1 → Pass 2 → Pass 3
9. Excel: 10-worksheet report generated
10. Approve: Teacher approves results
11. Publish: Teacher clicks Publish
11. Student Dashboard: Authenticated students see only their results

**Full 50-Student Test**: After pilot validates, process all 50 students.

## 7. Implementation Priority

### Phase 2 (Complete — Documentation and Framework)
- Architecture documents
- State machine design
- Configuration schema
- Pipeline framework (job management, stage execution)
- Dataset audit and ground truth

### Phase 3 (Next — Orchestration Implementation)
- Job state machine implementation
- Examination service with configuration
- Pipeline stage execution
- Recognition engine integration
- Grading pipeline integration
- Teacher review dashboard connection
- Excel export integration
- Publishing workflow

### Phase 4 (Following — Full Dataset Validation)
- Populate with 50-student dataset
- Validate all pipelines
- Generate final reports
- Student dashboard testing

## 8. Next Immediate Actions

1. **Create architecture documents** (complete — in progress)
2. **Implement job state machine** and examination service
3. **Connect recognition engines** to pipeline stages
4. **Connect grading pipeline** to orchestrator
5. **Test pilot workflow** end-to-end
6. **Populate with 50-student dataset**
7. **Validate and report**

The final product must behave like an autonomous examination-processing platform, not a collection of manually executed OCR and grading scripts.