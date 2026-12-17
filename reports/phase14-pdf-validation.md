# Phase 14 - PDF Rendering Validation

**Date:** Fri Dec 11 2026  
**Renderer:** `engines/pdf_renderer.py` (new, reusable)  
**Test corpus:** all 50 original student PDFs from `data/dataset/Student_Pdf/`  
(never the corrected PDFs)

## 1. Renderer Design

Priority order, with explicit failure at every level:

1. **PyMuPDF** (`fitz`) - full page rasterisation, configurable DPI.
2. **pdfminer embedded-image extraction** - for scanned PDFs whose pages are
   single JPEG/PNG XObjects (no poppler needed).
3. Explicit error result - never a silent placeholder.

Guarantees:
- Page-by-page rendering, **document order** preserved (1-based numbering).
- Configurable DPI (default 150).
- Page-count validation - expected count (from the document) is compared with
  rendered count and any mismatch is reported as an error.
- Per-page error capture - one bad page never aborts the whole document.
- Originals are read-only; images are written to
  `evaluation/rendered_pages/<source-hash>/`.

## 2. PyMuPDF Investigation

PyMuPDF was previously reported as unusable (a blocked native DLL). This run
**PyMuPDF imported and rendered successfully** (only a `fitz` deprecation
warning appears - `import pymupdf` is the future-proof name). Poppler is
therefore **not required** on this machine.

## 3. Results - All 50 PDFs

```
PDFs OK:      50/50
Pages:        200
Page images:  200   (every page produced an image)
Method:       pymupdf
Elapsed:      ~597 s  (~12 s per PDF on CPU)
Errors:       0 page-count mismatches, 0 page failures
```

Page-count distribution (matches the dataset metadata):

| Pages | Students |
|-------|----------|
| 2 | 4 |
| 3 | 1 |
| 4 | 40 |
| 5 | 1 |
| 6 | 4 |

Per-PDF details are stored in `evaluation/pdf_validation_results.json`
(source hash, page count, images rendered, method, errors, per-page dimensions).

## 4. Pipeline Integration

`PipelineStages.execute_preprocessing` now calls the renderer for PDF uploads
and records every rendered page in the job metadata. The recognition stage
OCRs each rendered page and stores per-page transcription, confidence, timing
and errors, then combines them into one approach-A record.

Verified end-to-end in the acceptance test: two real 4-page student PDFs were
uploaded through the normal API and processed completely (97 s and 82 s).

## 5. Honest Limitations

- Rendering is CPU-slow (~12 s/PDF at 150 DPI) - acceptable for batch grading,
  not for interactive use.
- DPI is configurable, but 200+ DPI will be proportionally slower.
- Page segmentation (question regions on a page) is still basic - the pipeline
  transcribes whole pages; mapping text to individual questions relies on
  question text matching.
- The `pdfminer` fallback path exists but was not exercised on these PDFs
  because PyMuPDF succeeded first (documented rather than fabricated).

## 6. Conclusion

**PDF rendering now works for all 50 original student documents (200/200
pages) without poppler**, using PyMuPDF with a pdfminer fallback. The earlier
"blocked" status is resolved.
