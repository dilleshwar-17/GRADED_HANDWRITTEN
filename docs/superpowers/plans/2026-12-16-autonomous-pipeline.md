# Autonomous Examination Evaluation Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build an autonomous pipeline that accepts teacher uploads (question paper, answer key, answer scripts), runs all 3 recognition models (Tesseract, TrOCR, Vision AI), compares scores, selects best per question, displays evidence in teacher dashboard with Excel/visualization, and publishes to student dashboard.

**Architecture:** The existing FastAPI backend and orchestrator already implement an 8-stage pipeline (INTAKE → PREPROCESSING → RECOGNITION → GRADING → VALIDATING_RESULTS → REVIEW_REQUIRED → APPROVED → PUBLISHED). This plan enhances it with: (1) keyword extraction from answer key for SA grading, (2) parallel execution of 3 recognition engines, (3) score comparison/selection logic, (4) enhanced teacher dashboard with evidence display, (5) student dashboard publishing.

**Tech Stack:** FastAPI (backend), Streamlit (teacher frontend), OpenAI Vision API (gpt-4o-mini), Tesseract OCR, TrOCR (CPU), PyMuPDF (PDF rendering), pandas/openpyxl (Excel), plotly (visualization)

**Spec:** Existing codebase in C:\Users\srira\Downloads\graded_handwritten

## Global Constraints

- All 3 recognition approaches must run and produce comparable scores per question
- Keyword-based SA grading must use answer key keywords (Q21-Q35) for matching
- Pipeline must be autonomous: teacher uploads → automatic processing → teacher review → publish
- Teacher dashboard must show evidence (transcriptions, per-model scores, selected best) per question
- Excel export must include per-question breakdown across all models
- Student dashboard must show only their own published results
- No breaking changes to existing API contracts
- Vision AI engine grade_all_pages_with_keywords() is already implemented and tested

## Review Focus

| Input/Condition | Expected Behavior | Test Location |
|----------------|-------------------|---------------|
| Answer key with missing SA keywords | Pipeline should still run, default to basic grading for those questions | Task 2 |
| One recognition engine fails (e.g., TrOCR timeout) | Pipeline continues with remaining engines, flags for review | Task 3 |
| All 3 engines disagree on MCQ answer | System flags for teacher review in Step 5 | Task 5 |
| Student answer script has missing pages | Engine returns "not_present" for those questions | Task 3 |
| No teacher approval given | Results stay in REVIEW_REQUIRED, not published to students | Task 7 |

---

### Task 1: Keyword Extraction from Answer Key

**Files:**
- Create: `app/orchestrator/keyword_extractor.py`
- Modify: `app/orchestrator/pipeline_stages.py` (import and use)
- Test: `tests/test_keyword_extractor.py`

**Interfaces:**
- Consumes: Parsed answer key dict from Step 1 (question_number → {type, correct_answer})
- Produces: `sa_keywords: Dict[str, List[str]]` mapping Q21-Q35 to keyword lists for matching

- [ ] **Step 1.1: Write the failing test**

```python
def test_extract_sa_keywords():
    from app.orchestrator.keyword_extractor import extract_sa_keywords
    answer_key = {
        "Q21": {"type": "Short_Answer", "correct": "A type of ML where the model is trained on labeled data with known inputs and outputs."},
        "Q22": {"type": "Short_Answer", "correct": "Overfitting; the model has memorized the training data but failed to generalize."},
    }
    keywords = extract_sa_keywords(answer_key)
    assert "Q21" in keywords
    assert "supervised" in keywords["Q21"] or "labeled" in keywords["Q21"]
    assert "overfitting" in keywords["Q22"]
    assert "memorized" in keywords["Q22"]
```

- [ ] **Step 1.2: Run test to verify it fails**

Run: `pytest tests/test_keyword_extractor.py::test_extract_sa_keywords -v`
Expected: FAIL with "No module named 'app.orchestrator.keyword_extractor'"

- [ ] **Step 1.3: Implement `extract_sa_keywords(answer_key: dict) -> dict[str, list[str]]` in `app/orchestrator/keyword_extractor.py`**

Approach: Use simple NLP (stopword removal, noun/verb extraction) or keyword splitting on semicolons/commas. Return dict mapping Q# → list of lowercase keywords.

- [ ] **Step 1.4: Run test to verify it passes**

Run: `pytest tests/test_keyword_extractor.py::test_extract_sa_keywords -v`
Expected: PASS

- [ ] **Step 1.5: Commit**

```bash
git add app/orchestrator/keyword_extractor.py tests/test_keyword_extractor.py
git commit -m "add keyword extractor for SA grading"
```

---

### Task 2: Enhanced Vision AI Engine Integration for Keyword-Based SA Grading

**Files:**
- Modify: `engines/vision_ai.py` (already has grade_all_pages_with_keywords - verify and enhance)
- Modify: `app/orchestrator/pipeline_stages.py` (call new method in execute_grading)

**Interfaces:**
- Consumes: 4 image paths, answer_key dict with SA keywords, max_marks_per_q
- Produces: Dict with per-question scores (float or "not_present"), confidence, processing_time

- [ ] **Step 2.1: Write the failing test**

```python
def test_grade_all_pages_with_keywords_returns_scores():
    from engines.vision_ai import VisionAIEngine
    engine = VisionAIEngine()
    # Mock the client call - use a test image or skip if no API key
    import pytest
    if not engine.client:
        pytest.skip("No Vision API credentials")
    result = engine.grade_all_pages_with_keywords(
        image_paths=["test_page1.png", "test_page2.png", "test_page3.png", "test_page4.png"],
        answer_key={"Q1": {"correct": "A", "type": "MCQ"}, "Q21": {"correct": "supervised learning", "type": "Short_Answer"}},
        max_marks_per_q={"Q1": 1.0, "Q21": 2.0}
    )
    assert "scores" in result
    assert "Q1" in result["scores"]
    assert "Q21" in result["scores"]
    assert result["confidence"] > 0
```

- [ ] **Step 2.2: Verify existing grade_all_pages_with_keywords works** (manual test already done)

Run: `cd C:/Users/srira/Downloads/graded_handwritten && python vision_ai_direct_grade.py`
Expected: Processes 10 students, outputs MCQ and SA graded counts

- [ ] **Step 2.3: Update pipeline_stages.execute_grading to call grade_all_pages_with_keywords**

In `pipeline_stages.py`, modify `execute_grading()` to:
1. Load answer key from examination config
2. Extract SA keywords using keyword_extractor
3. For each student, call `vision_engine.grade_all_pages_with_keywords(pages, answer_key, max_marks)`
4. Store results in job.metadata["grading_vision_ai"] with per-question scores

- [ ] **Step 2.4: Run integration test**

Run: `python -m pytest tests/test_pipeline_stages.py -v -k "grading"` (or create test)
Expected: Grading stage completes with per-question scores

- [ ] **Step 2.5: Commit**

```bash
git add app/orchestrator/pipeline_stages.py engines/vision_ai.py
git commit -m "integrate keyword-based SA grading into pipeline grading stage"
```

---

### Task 3: Parallel Recognition Engine Execution (Tesseract, TrOCR, Vision AI)

**Files:**
- Modify: `app/orchestrator/pipeline_stages.py` (execute_recognition)
- Modify: `engines/tesseract_engine.py`, `engines/trocr_engine.py` (ensure they return EngineOutput with per-question data)
- Create: `app/orchestrator/recognition_orchestrator.py` (new - coordinates parallel execution)

**Interfaces:**
- Consumes: Preprocessed image paths per student (4 pages)
- Produces: job.metadata["recognition_A"], ["recognition_B"], ["recognition_C"] each with EngineOutput

- [ ] **Step 3.1: Write the failing test**

```python
def test_recognition_orchestrator_runs_all_three():
    from app.orchestrator.recognition_orchestrator import run_all_recognitions
    from app.orchestrator.job_manager import JobRecord
    job = JobRecord(job_id="test", examination_id=1, student_id="Student_1", ...)
    job.metadata["preprocessed_pages"] = ["page1.png", "page2.png", "page3.png", "page4.png"]
    result = run_all_recognitions(job)
    assert "recognition_A" in result
    assert "recognition_B" in result
    assert "recognition_C" in result
    for key in ["recognition_A", "recognition_B", "recognition_C"]:
        assert "transcription" in result[key]
        assert "confidence_score" in result[key]
```

- [ ] **Step 3.2: Run test to verify it fails**

Run: `pytest tests/test_recognition_orchestrator.py::test_recognition_orchestrator_runs_all_three -v`
Expected: FAIL with "No module named 'app.orchestrator.recognition_orchestrator'"

- [ ] **Step 3.3: Implement `run_all_recognitions(job: JobRecord) -> dict` in `app/orchestrator/recognition_orchestrator.py`**

Use `asyncio.gather()` or `ThreadPoolExecutor` to run 3 engines in parallel:
- Approach A: Tesseract on preprocessed pages → concatenated transcription
- Approach B: TrOCR on preprocessed pages → concatenated transcription  
- Approach C: Vision AI process_images() on all 4 pages → transcription
Store each in job.metadata[f"recognition_{letter}"]

- [ ] **Step 3.4: Update pipeline_stages.execute_recognition to use recognition_orchestrator**

Replace sequential engine calls with single call to `run_all_recognitions(job)`

- [ ] **Step 3.5: Run integration test**

Run: `python -m pytest tests/test_pipeline_stages.py -v -k "recognition"`
Expected: Recognition stage runs all 3 engines and stores results

- [ ] **Step 3.6: Commit**

```bash
git add app/orchestrator/recognition_orchestrator.py app/orchestrator/pipeline_stages.py
git commit -m "add parallel recognition execution for 3 engines"
```

---

### Task 4: Score Comparison and Best-Score Selection Logic

**Files:**
- Create: `app/orchestrator/score_selector.py`
- Modify: `app/orchestrator/pipeline_stages.py` (execute_grading → after all grading, call selector)

**Interfaces:**
- Consumes: job.metadata with "grading_A", "grading_B", "grading_C", "grading_D" (per-question scores from each model)
- Produces: job.metadata["final_scores"] = dict[question] → {"score": float, "source": "A|B|C|D", "confidence": float, "evidence": {...}}

- [ ] **Step 4.1: Write the failing test**

```python
def test_score_selector_picks_best():
    from app.orchestrator.score_selector import select_best_scores
    grading_results = {
        "grading_A": {"Q1": 1.0, "Q2": 0.0, "Q21": 2.0},
        "grading_B": {"Q1": 1.0, "Q2": 1.0, "Q21": 1.0},
        "grading_C": {"Q1": 0.0, "Q2": 0.0, "Q21": 2.0},
        "grading_D": {"Q1": 1.0, "Q2": 0.0, "Q21": 2.0},
    }
    answer_key = {"Q1": {"correct": "A"}, "Q2": {"correct": "B"}, "Q21": {"correct": "supervised"}}
    result = select_best_scores(grading_results, answer_key)
    # Q1: A,B,D agree on 1.0 → pick highest confidence (assume D=0.95)
    assert result["Q1"]["score"] == 1.0
    assert result["Q1"]["source"] in ["A", "B", "D"]
    # Q2: A,C,D say 0.0, B says 1.0 → majority wins (0.0)
    assert result["Q2"]["score"] == 0.0
    # Q21: A,D say 2.0, B says 1.0, C says 2.0 → majority 2.0
    assert result["Q21"]["score"] == 2.0
```

- [ ] **Step 4.2: Run test to verify it fails**

Run: `pytest tests/test_score_selector.py::test_score_selector_picks_best -v`
Expected: FAIL with "No module named 'app.orchestrator.score_selector'"

- [ ] **Step 4.3: Implement `select_best_scores(grading_results: dict, answer_key: dict) -> dict` in `app/orchestrator/score_selector.py`**

Algorithm:
1. For each question Q1-Q35, collect scores from all available engines
2. For MCQ (Q1-Q20): Majority vote on correctness (1.0 vs 0.0); "not_present" = abstain; tie → highest confidence engine
3. For SA (Q21-Q35): Weighted average by confidence; "not_present" = exclude; if all "not_present" → "not_present"
4. Return dict with per-question: score, source_engine, confidence, evidence (all engine scores)

- [ ] **Step 4.4: Update pipeline_stages.execute_grading to call score_selector after all grading**

After running all 4 grading approaches, call `select_best_scores()` and store in `job.metadata["final_scores"]`

- [ ] **Step 4.5: Run integration test**

Run: `python -m pytest tests/test_pipeline_stages.py -v -k "grading"`
Expected: Grading stage produces final_scores with best selection

- [ ] **Step 4.6: Commit**

```bash
git add app/orchestrator/score_selector.py app/orchestrator/pipeline_stages.py
git commit -m "add score comparison and best-score selection logic"
```

---

### Task 5: Enhanced Teacher Dashboard - Step 5 Evidence Display

**Files:**
- Modify: `frontend/teacher_app.py` (Step 5: "Final Output & Scoring")
- Create: `frontend/components/evidence_display.py` (new - reusable evidence visualization)

**Interfaces:**
- Consumes: state.results with per-student runs including final_scores and per-engine evidence
- Produces: Interactive UI showing per-question breakdown, engine agreement, teacher override

- [ ] **Step 5.1: Write the failing test** (UI test via streamlit testing or manual verification)

```python
def test_step5_shows_evidence():
    # This is a UI test - verify via manual check
    pass
```

- [ ] **Step 5.2: Enhance Step 5 in teacher_app.py**

Replace current Step 5 (lines 481-532) with:
1. Student selector dropdown
2. Per-question table: Question # | Type | Answer Key | Engine A | Engine B | Engine C | Engine D | **Selected Best** | **Teacher Override**
3. Color coding: Green = all agree, Yellow = majority, Red = split/flagged
4. Expandable evidence per question: show transcriptions, confidence, raw model output
5. "Flag for review" checkbox per question
6. Save marks button posts to /api/submissions/{id}/approve with final_marks

- [ ] **Step 5.3: Add API endpoint for detailed evidence**

Modify `app/main.py` or create new endpoint `/api/submissions/{id}/evidence` returning per-question breakdown

- [ ] **Step 5.4: Manual verification**

Run Streamlit app, process a student, go to Step 5, verify evidence display works

- [ ] **Step 5.5: Commit**

```bash
git add frontend/teacher_app.py frontend/components/evidence_display.py app/main.py
git commit -m "enhance teacher dashboard Step 5 with evidence display"
```

---

### Task 6: Excel Export with Per-Question Breakdown

**Files:**
- Modify: `frontend/teacher_app.py` (Step 6: "Excel Sheet")

**Interfaces:**
- Consumes: state.results with final_scores and per-engine scores
- Produces: Excel file with multiple sheets

- [ ] **Step 6.1: Enhance Step 6 Excel generation**

Current Excel (lines 537-583) has 2 sheets. Add:
- Sheet 1: "Student Summary" - Student, Total Marks, Max Marks, Percentage, Status
- Sheet 2: "Per Question Breakdown" - Student, Q1, Q2, ..., Q35, Total (with engine columns)
- Sheet 3: "Engine Comparison" - Student, Question, Engine A, Engine B, Engine C, Engine D, Selected, Agreement
- Sheet 4: "Flags for Review" - Student, Question, Reason, Teacher Action

- [ ] **Step 6.2: Test Excel export**

Run Streamlit, process students, go to Step 6, download Excel, verify all sheets

- [ ] **Step 6.3: Commit**

```bash
git add frontend/teacher_app.py
git commit -m "enhance Excel export with per-question breakdown and engine comparison"
```

---

### Task 7: Visualization Enhancements

**Files:**
- Modify: `frontend/teacher_app.py` (Step 7: "Visualization")

**Interfaces:**
- Consumes: state.results with final_scores
- Produces: Interactive charts

- [ ] **Step 7.1: Enhance Step 7 visualizations**

Current (lines 589-608) has basic bar chart. Add:
- Histogram of score distribution
- Per-question accuracy heatmap (students × questions)
- Engine agreement rate chart
- MCQ vs SA performance comparison
- Flagged questions summary

- [ ] **Step 7.2: Test visualizations**

Run Streamlit, go to Step 7, verify all charts render

- [ ] **Step 7.3: Commit**

```bash
git add frontend/teacher_app.py
git commit -m "enhance visualizations with heatmaps and engine agreement charts"
```

---

### Task 8: Student Dashboard Publishing

**Files:**
- Modify: `app/main.py` (add student-facing endpoints)
- Create: `frontend/student_app.py` (new - student dashboard)
- Modify: `frontend/teacher_app.py` (Step 8: "Publish" - ensure it triggers student visibility)

**Interfaces:**
- Consumes: Published submissions (is_published=True)
- Produces: Student dashboard showing only their own results

- [ ] **Step 8.1: Add student API endpoints in app/main.py**

- GET `/api/student/results/{student_id}` - returns student's published results
- GET `/api/student/evidence/{student_id}` - returns per-question evidence for student
- Requires student authentication (simple token or exam code)

- [ ] **Step 8.2: Create student_app.py**

Simple Streamlit app:
- Login with student ID + exam code
- Shows: Total marks, per-question scores, teacher feedback
- Read-only (no editing)

- [ ] **Step 8.3: Update teacher_app.py Step 8**

Ensure "Publish" button sets is_published=True and student can access

- [ ] **Step 8.4: Test end-to-end**

Run both apps, teacher publishes, student logs in and sees results

- [ ] **Step 8.5: Commit**

```bash
git add app/main.py frontend/student_app.py frontend/teacher_app.py
git commit -m "add student dashboard and publishing flow"
```

---

### Task 9: Answer Key Upload Integration (Step 1 Enhancement)

**Files:**
- Modify: `frontend/teacher_app.py` (Step 1: "Examination")
- Modify: `app/main.py` (examination creation endpoint)

**Interfaces:**
- Consumes: Uploaded answer key file (CSV/txt)
- Produces: Parsed answer key stored in examination config with SA keywords extracted

- [ ] **Step 9.1: Enhance Step 1 answer key handling**

Current (lines 226-295) parses answer key but doesn't extract keywords. Update to:
1. Parse answer key → questions list
2. Call keyword_extractor.extract_sa_keywords() on SA questions
3. Store both in examination config
4. Display extracted keywords for teacher verification

- [ ] **Step 9.2: Update examination creation API**

Ensure `/api/examinations` accepts and stores answer_key_keywords

- [ ] **Step 9.3: Test answer key upload with keywords**

Run Streamlit, Step 1, upload answerkey.txt, verify keywords shown

- [ ] **Step 9.4: Commit**

```bash
git add frontend/teacher_app.py app/main.py app/orchestrator/keyword_extractor.py
git commit -m "integrate answer key keyword extraction in examination setup"
```

---

### Task 10: End-to-End Integration Test

**Files:**
- Create: `tests/test_e2e_pipeline.py`
- Run: Full pipeline via Streamlit or API

**Interfaces:**
- Full pipeline from teacher upload → student dashboard

- [ ] **Step 10.1: Write E2E test script**

```python
def test_full_pipeline():
    # 1. Create examination via API
    # 2. Upload answer key
    # 3. Upload 3 student scripts
    # 4. Trigger processing via pipeline_orchestrator
    # 5. Wait for completion
    # 6. Verify final_scores exist for all students
    # 7. Teacher approves via API
    # 8. Publish via API
    # 9. Student fetches results via API
    # 10. Verify data matches
    pass
```

- [ ] **Step 10.2: Run full pipeline manually**

1. Start FastAPI: `uvicorn app.main:app --port 8006`
2. Start Streamlit: `streamlit run frontend/teacher_app.py --server.port 3006`
3. Complete Steps 1-8 in teacher app with 3 test students
4. Start student app: `streamlit run frontend/student_app.py --server.port 3007`
5. Verify student sees results

- [ ] **Step 10.3: Fix any issues found**

- [ ] **Step 10.4: Commit**

```bash
git add tests/test_e2e_pipeline.py
git commit -m "add end-to-end integration test"
```

---

### Task 11: Documentation and Demo Preparation

**Files:**
- Create: `DEMO_GUIDE.md` (quick reference for client demo)
- Update: `SESSION_HANDOFF.md` (current state)
- Update: `FINAL_ANALYSIS_REPORT.md` (with autonomous pipeline results)

**Interfaces:**
- Human-readable documentation

- [ ] **Step 11.1: Create DEMO_GUIDE.md**

Include: URLs, login credentials, test data locations, expected outputs, talking points

- [ ] **Step 11.2: Update SESSION_HANDOFF.md**

Document: All phases complete, autonomous pipeline working, test results

- [ ] **Step 11.3: Commit**

```bash
git add DEMO_GUIDE.md SESSION_HANDOFF.md FINAL_ANALYSIS_REPORT.md
git commit -m "add demo documentation and final handoff"
```

---

## Execution Order

Tasks 1, 2, 9 can run in parallel (keyword extraction, Vision AI integration, answer key upload)
Task 3 depends on Task 1, 2
Task 4 depends on Task 3
Task 5, 6, 7 depend on Task 4
Task 8 depends on Task 5 (teacher approval flow)
Task 10 depends on all previous
Task 11 last

## Estimated Timeline

- Tasks 1, 2, 9: ~2 hours (parallel)
- Task 3: ~2 hours
- Task 4: ~1.5 hours
- Tasks 5, 6, 7: ~3 hours (parallel)
- Task 8: ~1.5 hours
- Task 10: ~2 hours
- Task 11: ~1 hour
- **Total: ~13 hours**