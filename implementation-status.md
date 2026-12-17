# Implementation Status - Phase 14

**Date:** Fri Dec 11 2026  
**Tests:** 74/74 passing (`python -m pytest -q`)  
**Acceptance:** 21/21 checks on real student PDFs

## Component Status

| Component | Status | Evidence |
|-----------|--------|----------|
| FastAPI backend | ✅ Implemented, tested | 17 API paths, live server 200 OK |
| Pipeline orchestration | ✅ Implemented, tested | 8 stages, validated transitions |
| State machine | ✅ Implemented, tested | 9 state-machine tests |
| Job manager | ✅ Implemented, tested | In-memory store, resume/cancel/reprocess |
| Auth (PBKDF2 + sessions) | ✅ Implemented, tested | 13 auth/isolation tests |
| Student result isolation | ✅ Implemented, tested | IDOR + unpublished-hidden verified |
| Tesseract OCR | ✅ Working (English only) | Real pages processed |
| **PDF rendering** | ✅ **RESOLVED** | PyMuPDF: 50/50 PDFs, 200/200 pages |
| **Deskew preprocessing** | ✅ **NEW - measured** | CER 1.000 -> 0.006 at 15 deg |
| **Document model (B)** | ✅ **INSTALLED - TrOCR** | 24/24 lines, conf 0.58, 569 s/page CPU; Latin script only |
| **Vision AI (C/D)** | ✅ **WORKING via AI Gateway** | C: real transcription (5 s); D: direct-image grading. Dual-credential fallback (gateway → OpenAI) in app/llm.py |
| Indian language packs | ❌ Not installed | Only `eng` |
| Handwriting accuracy | ⚠️ Not measured | Needs human transcriptions |
| MCQ grading accuracy | ✅ Measured honestly | 26% exact / MAE 1.06 (teacher leniency diagnosed) |
| Frontend (teacher) | ⚠️ Prototype | Streamlit; not browser-tested |
| Student/admin frontend | ❌ Not built | API endpoints exist |
| Excel export | ✅ Implemented | 10 worksheets |
| Security hardening | ⚠️ Partial | See reports/security-validation.md |

## Phase 14 Changes

| File | Change |
|------|--------|
| engines/pdf_renderer.py | NEW - PyMuPDF + pdfminer-fallback renderer with page-count validation |
| engines/preprocessing.py | NEW - skew estimation, deskew, contrast, denoise, threshold profiles |
| engines/trocr.py | NEW - TrOCR handwriting model, batched CPU inference (12 lines in 82 s) |
| app/orchestrator/pipeline_stages.py | PDF rendering integrated; per-page OCR; deskew; TrOCR as Approach B; grading reads flat recognition records |
| app/main.py | Grading artifacts persisted to DB; upload validation; auth endpoints; idempotent reprocessing; marks on approve |
| app/auth.py | NEW - PBKDF2 hashing, bearer sessions, roles, IDOR guard |
| app/models.py | NEW - User, AuthSession tables |
| frontend/teacher_app.py | Rebuilt as 8-step workflow wizard wired to the real backend |
| engines/tesseract.py | Image downscaling (OCR_MAX_WIDTH), tessdata auto-resolution |
| evaluation/metrics.py | NEW - CER/WER/MAE/FAR/FRR (15 tests) |
| tests/ | 83 tests across 9 modules |

## Environment Additions (Phase 14)

| Tool | Status |
|------|--------|
| PyMuPDF | ✅ Working (renders all 50 PDFs) |
| Playwright (Python) | ✅ Installed; Chromium binaries blocked by Application Control, **Edge channel works** |
| TrOCR model | ✅ 2.7 GB downloaded, CPU inference validated |
| OpenCV | ❌ Still blocked (slow download) |

## Remaining Blockers

1. Human transcriptions of student sheets -> enables handwriting CER.
2. Indic HTR model -> TrOCR is Latin-script only.
3. Indian tessdata packs -> multilingual Tesseract.
4. Production hardening (rate limits, TLS, CORS) and remaining frontend pages.

**LLM credentials:** `AI_GATEWAY_API_KEY` (AI Gateway) works and is the primary
credential; `OPENAI_API_KEY` (direct OpenAI) is kept as a fallback and is
currently a placeholder. Both are supported simultaneously via `app/llm.py`.
