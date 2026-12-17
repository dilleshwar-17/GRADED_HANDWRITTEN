# Phase 8 — Handwriting Recognition Experiments

**Execution Date**: 2026-12-14  
**Students**: 50 students × 1 representative page each  
**Conditions**: original, dark, skewed, blurred, noisy, combined  
**Approaches**: Tesseract (A), TrOCR (B), Vision AI (C/D)  

---

## 1. Project Inspection Summary

### Ground Truth Validation
- **50 students** with `ground_truth.json` containing 1,750 answer records
- **35 questions per student**: Q1–Q20 MCQ, Q21–Q35 Short-Answer
- **MCQ**: 1,000 entries fully populated from answer key + student CSVs + teacher marks
- **Short-Answer**: 750 entries with `ground_truth_source: "pending_transcription"`, `student_answer: ""`, `human_transcription: ""`
- **Teacher marks** available per student per question

### Phase 6 Status (Complete)
- 50 hash directories → 50 students (one-to-one mapping via `hash_to_student`)
- 250 condition variants generated (5 conditions × 50 students, first-page-only mode)
- 200 preprocessed outputs generated (4 per student × 50)
- All 5 condition variants: dark, skewed, blurred, noisy, combined
- Per-student: 1 representative page processed

### Existing Engine Implementations
- **Tesseract (A)**: `engines/tesseract.py` — working, English only, downscaling configured (OCR_MAX_WIDTH=1200)
- **TrOCR (B)**: `engines/trocr.py` — microsoft/trocr-base-handwritten, CPU inference (~24s/line)
- **Vision AI (C/D)**: `engines/vision_ai.py` — OpenAI Vision API with AI Gateway fallback

### Preprocessing Outputs
- 417 existing + 200 newly generated = 617 total preprocessed outputs on disk
- 4 types per student hash directory: deskew, contrast, denoise, binarize
- Directory pattern: `evaluation/images/preprocessed/<hash>/<type>_<params>_page_0001.png`

### Recognition Output Directories (to create)
- `evaluation/results/tesseract/`
- `evaluation/results/trocr/`
- `evaluation/results/vision_ai/`
- `evaluation/results/combined_results/`

---

## 2. Experimental Approaches

### Approach A — Tesseract OCR
- **Engine**: `engines/tesseract.py` — Tesseract 5.5.3
- **Language**: `eng` (English only)
- **Configuration**:
  - Image downscaling: `OCR_MAX_WIDTH=1200` (images wider than 1200px are downscaled)
  - Page-level transcription (no line segmentation)
  - Confidence scores from `pytesseract.image_to_data()`
- **Processing**: Full page at once via `pytesseract.image_to_string()`

### Approach B — TrOCR
- **Engine**: `engines/trocr.py` — microsoft/trocr-base-handwritten
- **Model**: 2.7 GB, CPU-only
- **Line Segmentation**: Horizontal projection before recognition
- **Max Lines**: `TROCR_MAX_LINES=12` (configurable, limits per-page processing)
- **Image Prep**: Convert to RGB, resize if width > 1600px
- **Processing**: Line crops batched in single model forward call
- **Known Limitation**: Latin-script only; NOT an Indic handwriting model

### Approach C/D — Vision AI
- **Engine**: `engines/vision_ai.py` — OpenAI Vision API
- **Model**: `VISION_MODEL` from config (default: `gpt-4o-mini` or similar)
- **Credentials**: AI Gateway primary, OpenAI direct as fallback
- **Image Encoding**: JPEG, quality=85, max dim 1400px (via `VISION_MAX_DIM`)
- **Processing**: Single-image transcription via chat.completions.create
- **Method C**: Transcription prompt (preserve handwritten text, no corrections)
- **Method D**: Direct grading prompt (marks + explanation JSON output)

---

## 3. Experimental Dataset

### Image Conditions Evaluated
| Condition | Source |
|-----------|--------|
| Original | Rendered page from corrected PDF |
| Dark | `evaluation/images/conditions/dark_page_XXXX.png` (contrast reduced) |
| Skewed | `evaluation/images/conditions/skewed_page_XXXX.png` (rotated) |
| Blurred | `evaluation/images/conditions/blurred_page_XXXX.png` (Gaussian blur) |
| Noisy | `evaluation/images/conditions/noisy_page_XXXX.png` (Gaussian noise added) |
| Combined | `evaluation/images/conditions/combined_page_XXXX.png` (all degradations) |

### Per-Student Structure
Each student hash directory contains:
- `page_0001.png` — original rendered page (first page only, default mode)
- `conditions/` subdirectory with 5 condition variants × 4 pages (but only page_0001 processed in first-page-only mode)
- `preprocessed/` subdirectory with 4 preprocessing types

### Question Boundary Extraction
For each student page, the following question regions need to be identified:
- MCQ questions (Q1–Q20): bubbles/fill-in areas
- Short-answer questions (Q21–Q35): free-text writing area

> **Note**: Full question boundary segmentation is a later refinement. Initial experiments transcribe the full page and post-process to extract per-question text.

---

## 4. Recognition Output Schema

For every experiment, the following fields are recorded:

| Field | Description |
|-------|-------------|
| `student_id` | e.g. "Student_1" |
| `original_image_id` | e.g. "page_0001" or hash dir name |
| `condition` | e.g. "original", "dark", "skewed", "blurred", "noisy", "combined" |
| `preprocessing_configuration` | e.g. "none", "deskew", "contrast", "denoise", "binarize" |
| `recognition_approach` | e.g. "tesseract", "trocr", "vision_ai" |
| `model_identifier` | e.g. "tesseract-5.5.3", "trocr-base-handwritten", "gpt-4o-mini" |
| `recognized_text` | Full transcribed text from the image |
| `processing_duration_ms` | Time to execute recognition |
| `api_cost_estimate` | Vision AI only; estimated USD cost |
| `error_information` | Error type and message if recognition failed |
| `execution_timestamp` | ISO-8601 datetime |
| `language` | Detected or assumed language ("en") |

### Output File Structure
```
evaluation/results/
├── tesseract/
│   ├── Student_1_dark.json
│   ├── Student_1_skewed.json
│   └── ... (5 conditions × 50 students)
├── trocr/
│   ├── Student_1_dark.json
│   └── ... (5 conditions × 50 students)
├── vision_ai/
│   ├── Student_1_dark.json
│   └── ... (5 conditions × 50 students)
└── combined_results/
    ├── recognition_comparison.csv
    ├── recognition_comparison.json
    └── phase8_summary.md
```

---

## 5. Fair Experimental Comparison

### Consistent Inputs Across All Approaches
| Aspect | Specification |
|--------|--------------|
| **Image inputs** | Same PNG file per condition per student |
| **Question boundaries** | Same page image used for all; full-page transcription initially |
| **Text extraction** | Raw output — preserve mistakes, cross-outs, working |
| **Evaluation dataset** | `ground_truth.json` (1,750 entries) |
| **Metrics** | CER, WER, exact match, per-question accuracy |
| **Model tuning** | No tuning on final evaluation ground truth |

### Prohibited Practices
- ❌ Do not correct student responses (preserve spelling mistakes, wrong answers, working)
- ❌ Do not tune models using final evaluation ground truth
- ❌ Do not silently exclude difficult answers
- ❌ Do not count multiple transformations of one student page as independent samples

---

## 6. Privacy and Cost Controls

### Consent and Authorization
- Student answer-sheet images are stored locally
- Vision AI API calls require explicit authorization
- No student-identifying information transmitted externally

### Cost Controls
- **Tesseract**: Local CPU only — no API cost
- **TrOCR**: Local CPU only — no API cost (24s/line on CPU)
- **Vision AI**: Estimate costs before large-scale runs; use controlled batches

### API Cost Estimation (Vision AI)
- ~1 image per student × 6 conditions × 50 students = 300 images
- Each image: ~$0.01–$0.03 (gpt-4o-mini vision pricing)
- **Estimated total**: $3–$9 for full Phase 8 Vision AI run
- Checkpoint after first 10 students to verify costs before continuing

---

## 7. Recognition Result Storage

### JSON Output per Sample
```json
{
    "student_id": "Student_1",
    "original_image_id": "page_0001",
    "condition": "dark",
    "preprocessing_configuration": "none",
    "recognition_approach": "tesseract",
    "model_identifier": "tesseract-5.5.3",
    "recognized_text": "Q1 A Q2 B Q3 A ...",
    "processing_duration_ms": 450,
    "api_cost_estimate": 0.0,
    "error_information": null,
    "execution_timestamp": "2026-12-14T14:30:00Z",
    "language": "en"
}
```

### Resumable Execution
- Results tracked in `evaluation/results/recognition_comparison.json`
- Batch IDs assigned per student × condition × approach
- Failed samples recorded with error info; can be re-executed
- Checkpoint after each student (50 checkpoints total)

---

## 8. Phase 9 Preparation — Accuracy Evaluation

After recognition, the following metrics will be calculated against `ground_truth.json`:

| Metric | Description |
|--------|-------------|
| **CER** | Character Error Rate across all transcribed text |
| **WER** | Word Error Rate across all transcribed text |
| **Exact Answer Accuracy** | Percentage of student answers matching ground truth exactly |
| **Question-Level Accuracy** | Per-question recognition correctness (MCQ vs Short-Answer) |
| **Condition-Specific Accuracy** | How each degradation affects recognition |
| **Preprocessing Improvement** | Whether deskew/contrast/denoise/binarize help or hurt |

### Metric Calculation Notes
- CER/WER computed via `jiwer` or manual edit distance
- MCQ answers extracted from transcribed text (e.g., "Q1 A" → answer "A")
- Short-answer comparisons note pending transcriptions; mark as "pending_transcription" if no human reference
- Condition-specific accuracy: compare across original, dark, skewed, blurred, noisy, combined
- Preprocessing: evaluate each of 4 types (deskew, contrast, denoise, binarize) against raw

---

## 9. Required First Checkpoint

**PHASE 8 FIRST CHECKPOINT** — After first valid batch execution:

- Students processed: [count]
- Pages processed: [count]
- Answers processed: [count]
- Approach: [tesseract|trocr|vision_ai]
- Model: [model identifier]
- Image condition: [original|dark|skewed|blurred|noisy|combined]
- CER: [value]
- WER: [value]
- Exact answer accuracy: [percentage]
- Processing time: [average ms]
- Measured cost: [USD, 0 for local]
- Main recognition errors: [description]
- Next action: [continue batch|switch approach|increase sample]

---

## 10. Completion Criteria

Phase 8 is complete only when:
1. ✅ All authorized and available samples processed (50 students × 6 conditions = 300 per approach)
2. ✅ All three approaches evaluated or blockers documented
3. ✅ All image conditions evaluated to extent supported by dataset
4. ✅ Predictions saved and traceable in `evaluation/results/`
5. ✅ Model configurations documented
6. ✅ Failed samples accounted for with error info
7. ✅ Phase 9 has sufficient validated inputs (CER/WER baselines established)

---

## 11. Documentation Updates

- [`evaluation/PHASE8_RECOGNITION_REPORT.md`](evaluation/PHASE8_RECOGNITION_REPORT.md) — this report
- [`evaluation/results/recognition_comparison.csv`](evaluation/results/recognition_comparison.csv) — machine-readable comparison
- [`evaluation/results/recognition_comparison.json`](evaluation/results/recognition_comparison.json) — full results dataset
- `PROJECT_STATUS.md` — update Phase 8 status, move to Phase 9
- `SESSION_HANDOFF.md` — update continuation point

---

**Next**: Execute Tesseract recognition on all 50 students × 6 conditions (300 images), save JSON results, then repeat for TrOCR and Vision AI.