# Phase 9 — Vision AI Short-Answer Transcription Plan

**Status**: Awaiting API access (classifier timeout)

---

## Objective

Generate transcriptions for 750 short-answer ground truth entries currently marked `ground_truth_source="pending_transcription"` using OpenAI Vision API (gpt-4o-mini).

---

## Current State

- **Ground truth**: 1,750 entries (1,000 MCQ populated, 750 Short-Answer pending)
- **Vision AI engine**: Initialized successfully with gpt-4o-mini client
- **Images available**: 50 students × 4 pages each in `evaluation/rendered_pages/{hash}/` and condition variants in `evaluation/images/conditions/{hash}/`
- **Test script**: `test_vision_one.py` ready for single-image validation

---

## Blocker

Auto mode classifier timing out on Python execution. Not a permanent block - retries should eventually succeed.

---

## Execution Plan (when classifier allows)

### Step 1: Single-image test
```bash
python test_vision_one.py
```
Validate transcription quality on one Student_1 page.

### Step 2: Batch transcription
```bash
python vision_ai_transcribe.py
```
Process all 750 short-answer entries:
- Groups by student (15 questions each: Q21-Q35)
- Uses `original` condition page images
- Updates `ground_truth.json` with `human_transcription` and changes source to `vision_ai`
- Saves progress every 50 transcriptions
- Rate limited with 0.5s delay between calls

### Step 3: Re-run Phase 9 CER/WER
```bash
python evaluation/phase9_cer_wer.py
```
Full CER/WER computation now possible with all 1,750 entries populated.

---

## Estimated Cost

- gpt-4o-mini: ~$0.15/1M input tokens, ~$0.60/1M output tokens
- Each image: ~500-1000 input tokens (downscaled to 1400px max), ~100-200 output tokens
- 750 images × ~1000 tokens = ~0.75M input + ~0.15M output ≈ **$0.20-0.30 total**

---

## Parallel Work While Waiting

1. **TrOCR (Approach B)**: Can be run on CPU independently (~570s/page × 300 = ~570 min)
2. **Phase 7**: Preprocessing evaluation with existing 376 preprocessed outputs
3. **Documentation**: Update PROJECT_STATUS.md and SESSION_HANDOFF.md
4. **Phase 10-11 prep**: Design grading evaluation scripts (transcription-based A/B/C + direct image D)