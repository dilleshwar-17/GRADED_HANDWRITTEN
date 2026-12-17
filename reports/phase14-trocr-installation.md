# Phase 14 - Document Model (Approach B) Installation & Validation

**Date:** Sat Dec 12 2026  
**Model:** `microsoft/trocr-base-handwritten` (TrOCR, transformer handwriting recognition)  
**Runtime:** PyTorch 2.13.0+cpu, transformers 4.57.6, CPU-only

## 1. What Was Installed

| Item | Detail |
|------|--------|
| Model | microsoft/trocr-base-handwritten (Vision Encoder-Decoder) |
| Download | 11 files, **2.7 GB**, 128.6 s (Hugging Face Hub) |
| Local cache | `C:\Users\srira\.cache\huggingface\hub\models--microsoft--trocr-base-handwritten` |
| Engine | `engines/trocr.py` - `TrOCREngine` (lazy loading, line segmentation) |
| Pipeline | Registered as **Approach B** (`B_DocumentModel_TrOCR`) |
| Persistence | Runs stored in `grading_runs` with real status and confidence |

No Hugging Face token was required (model is public). No API key is involved.

## 2. Design

- **Lazy loading**: the 2.7 GB model loads only on first inference (16 GB RAM machine).
- **Line segmentation**: pages are split into text lines with a horizontal
  projection before recognition, because TrOCR is a line-level model.
- **Real confidence**: mean token probability from `compute_transition_scores`.
- **Bounded runtime**: `TROCR_MAX_LINES` (default 24 lines/page) and
  `TROCR_MAX_PAGES` (default 1 page/submission).
- **No silent failures**: every error returns `EngineOutput(error=...)`.

## 3. Validation on a Real Student Page

Page 2 of Student_1's original answer sheet (rendered by PyMuPDF):

| Metric | Value |
|--------|-------|
| Lines segmented | 24 |
| Lines recognised | 24 |
| Confidence (mean token probability) | 0.580 |
| Processing time | **569 s (~9.5 min) on CPU** |
| Error | none |

Sample (verbatim, truncated):

```
21 . Supervised learning is a type of machine learning . If
that using label data to predict the output .
... structured data is a data that a machine ...
can easily understand . Mostly it's in a spreadsheet ...
... Semi-stuctured data is a data that a machine ...
... and human can both understand . Mostly it's in ...
```

Compare Tesseract on the same page: `Supervised learning is a type of machine iting` -
TrOCR produces more coherent English on legible lines.

## 4. Honest Limitations

| Limitation | Evidence |
|------------|----------|
| **Slow on CPU** | 569 s for 24 lines (~24 s/line). 200 dataset pages would take ~30+ hours - only viable for pilots or subsets. |
| **Hallucination on illegible lines** | Output contains invented sentences (e.g. a line about "the Government of Australia") where handwriting was unreadable. Marks from B alone must be treated with caution. |
| **Latin script only** | `trocr-base-handwritten` is English/Latin handwriting - it is NOT an Indic script model. Tamil/Telugu/Bengali/Devanagari handwriting remains unsupported. |
| Pooler weights warning | Harmless (the pooler is not used for generation); noted for transparency. |

## 5. Status Classification

| Aspect | Status |
|--------|--------|
| Model installed & loads on CPU | ✅ Tested successfully |
| Real page recognition | ✅ Tested successfully (with limitations above) |
| Pipeline integration (Approach B) | ✅ Implemented, unit-tested (blocked path + segmentation) |
| Indic handwriting | ❌ Not supported by this model |

This is a genuine, validated handwriting model - not a placeholder. It is
documented as Latin-script and CPU-slow, and the system does not claim
otherwise.
