# Pipeline State Machine Design

## 1. Overview

This document defines the job state machine that orchestrates the autonomous examination evaluation pipeline. The state machine ensures proper sequencing, error handling, and progress tracking for each student submission.

## 2. State Diagram

```
UPLOADED → VALIDATING → PREPROCESSING → RECOGNITION → GRADING → 
VALIDATING_RESULTS → REVIEW_REQUIRED → APPROVED → PUBLISHED
                       └──────────────┘
                      (cancellation/rollback)
```

Individual submissions may have different states. The entire examination is NOT marked failed because one student's document fails.

## 2.1 State Definitions

### UPLOADED
- **Entry point**: New examination submission received
- **What's set**: Files received, basic metadata recorded
- **Validation**: File type validation, size check, duplicate hash check
- **Next**: Move to VALIDATING when validation complete

### VALIDATING
- **Actions**: Document validation, consent verification, duplicate checking
- **Checks**: 
  - PDF validity (can be opened)
  - Answer key format validity
  - Rubric structure validity
  - Student identifier consistency
  - Duplicate file hash check
- **Flags**: Set if validation finds issues
- **Next**: Move to PREPROCESSING if valid; stay in VALIDATING with issues flagged for teacher review

### PREPROCESSING
- **Actions**: PDF rendering, skew correction, noise reduction, layout detection
- **Operations**:
  - Render PDF pages as images (within constraints)
  - Detect and correct skew/rotation
  - Assess image quality (brightness, contrast, blur)
  - Apply preprocessing improvements where appropriate
  - Detect page layout, question regions, answer areas
  - Associate regions with question numbers
  - Identify languages/scripts
- **Output**: Preprocessing artifacts stored, linked to job
- **Flags**: Mark if preprocessing uncertain; move to REVIEW_REQUIRED
- **Next**: Move to RECOGNITION when complete

### RECOGNITION
- **Actions**: Run all configured recognition approaches (A, B, C)
- **Operations**:
  - Approach A: Tesseract OCR with examination languages
  - Approach B: IndicDocParser/IndicOCR if available
  - Approach C: OpenAI Vision AI with examination model config
- **Sequential execution**: One page at a time; no concurrent large model loads
- **Retry logic**: Transient failures retried (3 attempts); persistent failures marked
- **Output storage**: Every model output stored independently
- **Flags**: Mark if all approaches fail; move to REVIEW_REQUIRED
- **Next**: Move to GRADING when all approaches complete

### GRADING
- **Actions**: Rubric-based grading for every identified answer
- **Operations**:
  - For each answer: retrieve question, answer key, rubric
  - Method A: Tesseract transcription → grading
  - Method B: Document-model transcription → grading (if available)
  - Method C: Vision AI transcription → grading
  - Method D: Direct-image grading (independent of OCR)
- **Storage**: Marks, explanations, evidence, model metadata, confidence/uncertainty
- **Constraints**: 
  - Marks must not exceed maximum per question or total
  - Direct-image path must NOT depend on OCR transcription
  - System must NOT invent rubrics or award marks without evidence
- **Output**: Grading results stored per answer per approach
- **Next**: Move to VALIDATING_RESULTS when complete

### VALIDATING_RESULTS
- **Actions**: Automated validation checks
- **Checks** (from Phase 2 requirements):
  - Missing answers (questions with no detected transcription)
  - Unrecognised question numbers
  - Duplicate answers
  - Unreadable handwriting (confidence below threshold)
  - Inconsistent question mappings
  - Marks exceeding maximum marks
  - Missing grading outputs (engine failures)
  - Disagreement between grading approaches
  - Uncertain/low-quality recognition
  - Suspiciously high scores on incorrect answers
- **Flagging**: Uncertain cases flagged for teacher review
- **Never silently accept** low-confidence or contradictory results
- **Next**: Move to REVIEW_REQUIRED when complete

### REVIEW_REQUIRED
- **Actions**: Teacher review dashboard available
- **Teacher can**:
  - View student submission, original image, extracted answer
  - View recognition results from all approaches
  - View marks and explanations from each grading path
  - View disagreement indicators
  - Correct transcription
  - Correct marks
  - Add comments
  - Approve individual answers
  - Approve complete student result
- **Three-pass history**:
  - Pass 1: Initial grading
  - Pass 2: Teacher corrections
  - Pass 3: Final approval
- **Version history**: All previous outputs preserved
- **Audit records**: Who made which change, when, why
- **Next**: Move to APPROVED when teacher approves; move back to VALIDATING_RESULTS if issues found

### APPROVED
- **Actions**: Teacher has approved all student results
- **What's set**: All students have been through review; approvals recorded
- **Next**: Move to PUBLISHED when teacher clicks Publish; can move back to REVIEW_REQUIRED if changes needed

### PUBLISHED
- **Actions**: Results published; audit trail recorded
- **Student access**: Authenticated students can view ONLY their own results
- **Teacher access**: Teachers can view complete examination
- **Publishing**: Explicit teacher action; not automatic
- **Audit trail**: Who published, when, what was published
- **Immutable**: Published results retain approval and audit history
- **Next**: No further automatic progression; manual unpublish or archival

## 3. State Transitions

| From → To | Condition | Action |
|-----------|-----------|--------|
| UPLOADED → VALIDATING | Validation started | Begin document validation |
| VALIDATING → PREPROCESSING | Validation passed | Validation passed; no critical issues |
| VALIDATING → REVIEW_REQUIRED | Validation issues found | Issues flagged for teacher review |
| PREPROCESSING → RECOGNITION | Preprocessing complete | Preprocessing artifacts ready |
| RECOGNITION → GRADING | All engines complete | All model outputs stored |
| GRADING → VALIDATING_RESULTS | Grading complete | Grading results stored |
| VALIDATING_RESULTS → REVIEW_REQUIRED | Validation complete | Ready for teacher review |
| REVIEW_REQUIRED → APPROVED | Teacher approved | Teacher clicked approve |
| APPROVED → PUBLISHED | Teacher published | Teacher explicitly published |
| Any → UPLOADED | Cancellation/reprocessing | Job cancelled; reset for reprocessing |
| Any → VALIDATING | Job reprocessing | Job reset and reprocessed |
| APPROVED/PUBLISHED → Any | Cancellation | Job marked cancelled; history preserved |

## 4. Job Tracking Structure

Each job stores:

```json
{
  "job_id": "unique-id",
  "examination_id": "exam-id",
  "student_id": "student-id-or-null",
  "state": "UPLOADED|VALIDATING|...|PUBLISHED",
  "stage": "intake|preprocessing|recognition|grading|validation|review|published",
  "step": "specific-step-within-stage",
  "progress_percent": 0-100,
  "errors": [
    {"code": "ERROR_CODE", "message": "human-readable", "fatal": true/false}
  ],
  "warnings": [
    {"code": "WARN_CODE", "message": "human-readable"}
  ],
  "created_at": "timestamp",
  "updated_at": "timestamp",
  "started_at": "timestamp optional",
  "completed_at": "timestamp optional",
  "stage_progress": {
    "recognition": {"engines_run": ["A","B","C"], "engines_complete": ["A","B"], "last_error": null},
    "grading": {"paths_run": ["A","B","C","D"], "paths_complete": ["A","C"], "last_error": null}
  },
  "stage_history": [
    {"state": "UPLOADED", "timestamp": "2026-01-01T10:00:00", "action": "upload_received"},
    {"state": "VALIDATING", "timestamp": "2026-01-01T10:05:00", "action": "validation_complete"}
  ],
  "version_history": [
    {"run_number": 1, "timestamp": "2026-01-01T10:00:00", "outputs": {"recognition": {...}, "grading": {...}}},
    {"run_number": 2, "timestamp": "2026-01-02T10:00:00", "outputs": {"recognition": {...}, "grading": {...}}}
  ],
  "metadata": {
    "file_hash": "sha256:...",
    "page_count": 5,
    "languages_detected": ["en"],
    "student_count": 1,
    "examination_config": { ... }
  }
```

## 5. Examination-Level vs Submission-Level States

### Examination-Level States (high-level overview)

| State | Description |
|---------|-------------|
| DRAFT | Examination being created; not yet published |
| VALIDATING | Examination documents being validated |
| PROCESSING | Students being processed through pipeline |
| REVIEW | Teacher review in progress |
| APPROVED | Teacher has approved all student results |
| PUBLISHED | Results published; students can view own results |

### Submission-Level States (detailed, per the state machine)

Each student submission has its own state path through the detailed state machine. An examination can have students in different states simultaneously.

## 6. Failure Handling

### Transient Failures
- Retry count: 3 attempts with exponential backoff
- If retried successfully: resume from last completed step
- If all 3 fail: mark as persistent error; move to REVIEW_REQUIRED

### Persistent Failures
- Engine failure: mark engine as failed; continue with other engines
- PDF rendering failure: mark as constrained; move to REVIEW_REQUIRED
- Grading failure: mark specific answer as ungraded; continue with other answers

### Examination-Level Failure
- **Never mark entire examination as failed because one student's document fails**
- Each student progresses independently through the state machine
- Examination state reflects the "worst case" among students (e.g., if any student is in REVIEW_REQUIRED, examination is in REVIEW state)
- All other students continue processing

### Error Recording
- Every error recorded with code, message, fatal flag
- Errors displayed in teacher dashboard
- Errors do not prevent pipeline continuation for other students/answers

## 7. Cancellation and Resume

### Cancellation
- Teacher or system can cancel a job at any stage
- On cancellation: 
  - Current stage stopped
  - State moved to a cancellation state
  - Partial results preserved in version history
  - No data overwritten; audit trail updated

### Resume After Interruption
- If job interrupted mid-processing:
  - Check last completed stage from state history
  - Resume from that stage
  - Skip already-completed steps
  - Retry failed steps
  - Preserve all previous version history

### Resume After Configuration Change
- If examination configuration changed (e.g., new model added):
  - Job can be safely reprocessed
  - Previous version history preserved
  - Do not overwrite previous grading runs
  - New configuration applied on reprocessing

## 8. Multi-Student Examination Handling

### Examination with N Students

- Each student has independent job state
- Students progress through states at different rates
- Examination-level state reflects the "collective worst case"
- Example: If 4/50 students are in REVIEW_REQUIRED, examination state is REVIEW

### Examination State Aggregation

| Examination State | Condition |
|-----------|-----------|
| DRAFT | No students started |
| VALIDATING | Any student in VALIDATING |
| PROCESSING | Any student in PREPROCESSING, RECOGNITION, or GRADING |
| REVIEW | Any student in REVIEW_REQUIRED or APPROVED pending |
| APPROVED | All students APPROVED; none PUBLISHED |
| PUBLISHED | All students PUBLISHED |

## 9. State Machine Diagram (Mermaid)

```mermaid
stateDiagram-v2
    [*] --> UPLOADED
    UPLOADED --> VALIDATING
    VALIDATING --> PREPROCESSING
    VALIDATING --> REVIEW_REQUIRED : validation issues
    PREPROCESSING --> RECOGNITION
    RECOGNITION --> GRADING
    GRADING --> VALIDATING_RESULTS
    VALIDATING_RESULTS --> REVIEW_REQUIRED
    REVIEW_REQUIRED --> APPROVED : teacher approval
    APPROVED --> PUBLISHED : teacher publish
    PUBLISHED --> * : cancellation
    REVIEW_REQUIRED --> VALIDATING_RESULTS : teacher requests reprocessing
    APPROVED --> VALIDATING_RESULTS : teacher requests reprocessing
    UPLOADED --> * : cancellation
    RECOGNITION --> GRADING : engines complete
    GRADING --> VALIDATING_RESULTS : grading complete
```

## 9. Exception Handling

### Critical Exceptions

| Exception | Handling |
|-----------|----------|
| Corrupted PDF | Mark as unprocessable; record error; move to REVIEW_REQUIRED |
| Missing answer key | Prevent progression; stay in VALIDATING; teacher must provide key |
| Model unavailable | Mark engine as BLOCKED; continue with other engines |
| API rate limit | Retry with exponential backoff; respect rate limits |
| Memory exhaustion | Skip current page; continue with next; log memory usage |
| Student file corrupted | Skip student; continue with remaining students; record error |

### Non-Fatal vs Fatal
- **Non-fatal**: Student-specific issues; continue with other students
- **Fatal**: Examination-level issues (no answer key, no valid PDFs); prevent progression until resolved

---
*This state machine ensures proper orchestration of the autonomous pipeline while allowing individual student submissions to progress independently.*