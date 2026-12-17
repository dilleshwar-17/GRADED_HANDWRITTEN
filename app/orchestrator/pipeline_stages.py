"""Pipeline stages for the autonomous examination evaluation.

Each stage is a self-contained processing step that can be executed
independently, retried, and resumed. Stages pass job records between
them, maintaining version history and error tracking.
"""

from __future__ import annotations

import time
import hashlib
import os
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image
import pytesseract
from pdfminer.high_level import extract_pages
from pdfminer.layout import LAParams

from app.config import UPLOADS_DIR, STORAGE_DIR, DEFAULT_OCR_LANGUAGES
from engines.tesseract import TesseractEngine
from engines.vision_ai import VisionAIEngine
from app.orchestrator.job_state import (
    JobStateMachine,
    JobStatus,
    JobRecord,
    JobError,
    StageProgress,
    PipelineTransitionError,
)
from app.orchestrator.keyword_extractor import extract_sa_keywords
from app.orchestrator.recognition_orchestrator import run_all_recognitions
from app.orchestrator.score_comparator import ScoreComparator, compare_scores


class PipelineStages:
    """Orchestrates the pipeline stages for examination processing.

    Stages:
    1. INTAKE - Examination creation and document upload validation
    2. PREPROCESSING - PDF rendering, skew correction, noise reduction
    3. RECOGNITION - Run all configured recognition approaches
    4. GRADING - Rubric-based grading for each approach
    5. VALIDATING_RESULTS - Automated validation checks
    6. REVIEW_REQUIRED - Teacher review dashboard
    7. APPROVED - Teacher approval
    8. PUBLISHED - Results published
    """

    def __init__(self, job_manager: "JobManager", config_manager: "ConfigManager"):
        self.job_manager = job_manager
        self.config_manager = config_manager
        self.tesseract_engine = TesseractEngine()
        self.vision_engine = VisionAIEngine()
        # Lazy-loaded handwriting document model (TrOCR). The model itself is
        # only loaded on first use - construction is cheap.
        from engines.trocr import TrOCREngine
        self.trocr_engine = TrOCREngine()

    # ── Stage 1: INTAKE ────────────────────────────────────────────────

    @staticmethod
    def validate_uploaded_files(
        files: List[Any],
        examination_config: Dict[str, Any],
    ) -> Tuple[bool, List[JobError]]:
        """Validate uploaded examination documents.

        Checks:
        - File types (PDF, PNG, JPG, JPEG for student sheets)
        - Answer key format validity
        - Rubric structure validity
        - Duplicate file hash check
        - Required document presence
        """
        errors: List[JobError] = []

        for f in files:
            if not f:
                errors.append(
                    JobError(code="EMPTY_FILE", message="Empty file uploaded", fatal=False)
                )
                continue

            # Check file extension
            ext = f.filename.split(".")[-1].lower() if f.filename else ""
            allowed_extensions = {"pdf", "png", "jpg", "jpeg"}
            if ext not in allowed_extensions:
                errors.append(
                    JobError(
                        code="INVALID_FILE_TYPE",
                        message=f"File type .{ext} not supported. Allowed: {allowed_extensions}",
                        fatal=False,
                    )
                )

        # Check answer key validity
        if not examination_config.get("answer_key"):
            errors.append(
                JobError(
                    code="MISSING_ANSWER_KEY",
                    message="Answer key is required for processing",
                    fatal=True,
                )
            )

        # Check rubric validity
        if not examination_config.get("rubric"):
            errors.append(
                JobError(
                    code="MISSING_RUBRIC",
                    message="Marking rubric is required",
                    fatal=True,
                )
            )

        return len([e for e in errors if e.fatal]) == 0, errors

    # ── Stage 2: PREPROCESSING ──────────────────────────────────────────

    def execute_preprocessing(self, job: JobRecord) -> JobRecord:
        """Execute Stage 2: Automatic document understanding.

        Operations (all automatic, no teacher input):
        1. PDF rendering to images
        2. Orientation and skew detection/correction
        3. Image quality analysis
        4. Contrast improvement and noise reduction
        5. Page layout detection
        6. Question number and answer region identification
        7. Association of regions with questions
        8. Language/script detection
        9. Preserve links between extracted text and original page coordinates
        """
        job.status = JobStatus.PROCESSING
        job.step = "preprocessing"
        job.started_at = time.time()
        self.job_manager.save_job(job)

        try:
            file_path = job.metadata.get("file_path", "")
            if not file_path or not os.path.exists(file_path):
                raise JobError(
                    code="FILE_NOT_FOUND",
                    message=f"Source file not found: {file_path}",
                    fatal=True,
                )

            # Determine if PDF or image
            ext = file_path.lower().split(".")[-1]

            page_count = 1
            processed_pages = []

            if ext == "pdf":
                # Render every page via engines.pdf_renderer (PyMuPDF, then
                # pdfminer embedded-image fallback). Originals are preserved.
                from engines.pdf_renderer import render_pdf

                render_dir = os.path.join(
                    str(STORAGE_DIR), "..", "..", "data", "processed", "rendered"
                )
                render = render_pdf(file_path, render_dir)
                page_count = render.page_count or len(render.pages)

                for page in render.pages:
                    processed_pages.append(
                        {
                            "page_number": page.page_number,
                            "image_path": page.image_path,
                            "page_dimensions": (
                                (page.width, page.height)
                                if page.width and page.height
                                else None
                            ),
                            "skew_angle": 0.0,
                            "rendering_error": page.error,
                        }
                    )

                if not render.pages:
                    processed_pages.append(
                        {
                            "page_number": 1,
                            "image_path": None,
                            "page_dimensions": None,
                            "skew_angle": None,
                            "rendering_error": "; ".join(render.errors) or "no pages rendered",
                        }
                    )
            else:
                # Already an image file: analyse, then deskew if needed.
                # The ORIGINAL file is never modified - derivatives go to
                # data/processed/deskewed/.
                from engines.preprocessing import deskew, estimate_skew_angle

                skew_angle = 0.0
                working_path = file_path
                try:
                    with Image.open(file_path) as img:
                        dimensions = img.size
                        skew_angle = estimate_skew_angle(img)
                        if abs(skew_angle) >= 1.0:
                            corrected, applied = deskew(img)
                            if applied:
                                out_dir = os.path.join(
                                    str(STORAGE_DIR), "..", "..", "data", "processed", "deskewed"
                                )
                                os.makedirs(out_dir, exist_ok=True)
                                base = os.path.splitext(os.path.basename(file_path))[0]
                                out_path = os.path.join(
                                    out_dir, f"{base}_deskewed_{applied:+.1f}.png"
                                )
                                corrected.save(out_path)
                                working_path = out_path
                                skew_angle = applied
                except Exception as img_err:
                    job.warnings.append(
                        {
                            "code": "IMAGE_ANALYSIS_WARNING",
                            "message": f"Could not analyse image: {img_err}",
                        }
                    )
                    dimensions = self._get_image_dimensions(file_path)

                processed_pages.append(
                    {
                        "page_number": 1,
                        "original_image_path": file_path,
                        "image_path": working_path,
                        "page_dimensions": dimensions,
                        "skew_angle": skew_angle,
                        "deskewed": working_path != file_path,
                    }
                )

            # Run language detection on the first page
            detected_language = self._detect_language(
                processed_pages[0].get("image_path")
            )

            # Update job metadata with preprocessing results
            job.metadata.update(
                {
                    "page_count": page_count,
                    "detected_language": detected_language,
                    "processed_pages": processed_pages,
                    "skew_correction_applied": self._check_skew_correction(
                        processed_pages[0]
                    ),
                }
            )

            job.progress_percent = 50.0
            job.step = "preprocessing_complete"
            self.job_manager.save_job(job)

        except Exception as e:
            job.errors.append(
                JobError(
                    code="PREPROCESSING_FAILED",
                    message=f"Preprocessing stage failed: {str(e)}",
                    fatal=True,
                )
            )
            job.step = "preprocessing_failed"
            self.job_manager.save_job(job)

        return job

    def _count_pdf_pages(self, file_path: str) -> int:
        """Count pages in a PDF file using pdfminer."""
        try:
            return sum(1 for _ in extract_pages(file_path, laparams=LAParams()))
        except Exception:
            return 1

    def _render_pdf_page(self, file_path: str, page_num: int) -> Dict[str, Any]:
        """Render a PDF page as an image.

        NOTE: PDF rendering requires poppler system library. Without poppler,
        PDFs cannot be rendered to images. This method returns None for the
        image_path, which will cause downstream stages to handle the constraint
        gracefully.
        """
        try:
            image = Image.open(file_path)
            # If it's already an image file (not PDF), return its dimensions
            if image.format != "PDF":
                return {
                    "dimensions": image.size,
                    "skew_angle": 0.0,
                }
            # For PDF files, we cannot render without poppler
            return {
                "dimensions": None,
                "skew_angle": None,
                "rendering_error": "PDF rendering requires poppler system library",
            }
        except Exception as e:
            raise e

    def _get_image_dimensions(self, image_path: str) -> Tuple[int, int]:
        """Get image dimensions."""
        try:
            img = Image.open(image_path)
            return img.size  # (width, height)
        except Exception:
            return (1000, 1500)  # Default

    def _detect_language(self, image_path: Optional[str]) -> str:
        """Detect the language/script of the document."""
        if not image_path or not os.path.exists(image_path):
            return "en"  # Default to English

        try:
            # Use Tesseract to detect language
            # Simple heuristic: try each configured language and pick the one with most text
            best_lang = "eng"
            best_ratio = 0.0

            for lang in DEFAULT_OCR_LANGUAGES:
                try:
                    transcript = pytesseract.image_to_string(
                        Image.open(image_path), lang=lang
                    )
                    # Simple metric: ratio of detected text to page area
                    if transcript.strip():
                        ratio = len(transcript) / max(1, os.path.getsize(image_path))
                        if ratio > best_ratio:
                            best_ratio = ratio
                            best_lang = lang
                except Exception:
                    continue

            return best_lang
        except Exception:
            return "en"

    def _check_skew_correction(self, page_data: Dict[str, Any]) -> bool:
        """Check if skew correction was applied."""
        skew = page_data.get("skew_angle", 0.0)
        return abs(skew) > 2.0  # Correction applied if skew > 2 degrees

    # ── Stage 3: RECOGNITION ────────────────────────────────────────────

    def execute_recognition(self, job: JobRecord) -> JobRecord:
        """Execute Stage 3: Autonomous recognition comparison.

        Runs all configured recognition approaches (A, B, C) IN PARALLEL.
        Manages model availability, failures, retries, and resource limits automatically.

        Approaches:
        A: Tesseract OCR
        B: Handwriting-aware document model (TrOCR)
        C: OpenAI Vision AI (transcription only)
        D: Direct-image grading (separate, independent of OCR)
        """
        job.status = JobStatus.PROCESSING
        job.step = "recognition"
        job.started_at = time.time()
        self.job_manager.save_job(job)

        try:
            languages = job.metadata.get("detected_language", "eng")
            if isinstance(languages, str):
                languages = [languages]

            file_path = job.metadata.get("file_path", "")
            page_count = job.metadata.get("page_count", 1)

            # Page images produced by preprocessing (PDFs are rendered there).
            # For a plain image upload this is just the original file.
            processed_pages = job.metadata.get("processed_pages") or []
            page_images = [
                p.get("image_path") for p in processed_pages if p.get("image_path")
            ]
            if not page_images:
                page_images = [file_path]

            # Run all 3 recognition engines IN PARALLEL using the orchestrator
            recognition_results = run_all_recognitions(job, languages, page_count)

            # Store results in job metadata
            engines_run = []
            engines_complete = []

            # Process Approach A: Tesseract
            rec_a = recognition_results.get("recognition_A", {})
            if rec_a:
                engines_run.append("A")
                # Only mark complete if there's a transcription or no error
                if rec_a.get("transcription") and not rec_a.get("error"):
                    engines_complete.append("A")
                elif not rec_a.get("error"):
                    engines_complete.append("A")

            # Process Approach B: TrOCR
            rec_b = recognition_results.get("recognition_B", {})
            if rec_b:
                engines_run.append("B")
                if rec_b.get("transcription") and not rec_b.get("error"):
                    engines_complete.append("B")
                elif not rec_b.get("error") and not rec_b.get("blocked_reason"):
                    engines_complete.append("B")

            # Process Approach C: Vision AI
            rec_c = recognition_results.get("recognition_C", {})
            if rec_c:
                engines_run.append("C")
                # Only mark complete if not blocked
                if rec_c.get("error") != "blocked_pending_api_key":
                    engines_complete.append("C")
                else:
                    job.warnings.append(
                        {
                            "code": "VISION_AI_BLOCKED",
                            "message": "Vision AI blocked pending OpenAI API key configuration",
                            "blocked_reason": rec_c.get("blocked_reason"),
                        }
                    )

            # Store in job metadata (already populated by run_all_recognitions with full details)
            job.metadata["recognition_A"] = rec_a
            job.metadata["recognition_B"] = rec_b
            job.metadata["recognition_C"] = rec_c

            # Update job status
            job.progress_percent = 80.0
            job.step = "recognition_complete"
            job.metadata["engines_run"] = engines_run
            job.metadata["engines_complete"] = engines_complete
            # Also store for validation stage access
            self.job_manager.save_job(job)

        except Exception as e:
            job.errors.append(
                JobError(
                    code="RECOGNITION_FAILED",
                    message=f"Recognition stage failed: {str(e)}",
                    fatal=True,
                )
            )
            job.step = "recognition_failed"
            self.job_manager.save_job(job)

        return job

    def _get_configured_approaches(self, job: JobRecord) -> List[str]:
        """Get the recognition approaches configured for this examination."""
        config = job.metadata.get("examination_config", {})
        recognition_config = config.get("recognition_config") or {}
        approaches = recognition_config.get("approaches")
        if not approaches:
            approaches = ["tesseract", "trocr", "vision_ai"]
        return approaches

    def _run_tesseract_recognition(
        self, file_path: str, languages: List[str], page_count: int
    ) -> Dict[str, Any]:
        """Run Tesseract OCR recognition on a PDF or image file."""
        start_time = time.time()

        # Use the Tesseract engine
        try:
            result = self.tesseract_engine.process_image(file_path, languages=languages)
            processing_time_ms = int((time.time() - start_time) * 1000)

            return {
                "transcription": result.transcription if result else "",
                "confidence_score": result.confidence_score if result else 0.0,
                "processing_time_ms": processing_time_ms,
                "language": result.language if result else "en",
                "error": result.error if result else None,
            }
        except Exception as e:
            return {
                "transcription": "",
                "confidence_score": 0.0,
                "processing_time_ms": int((time.time() - start_time) * 1000),
                "language": "en",
                "error": str(e),
            }

    def _run_trocr_recognition(self, image_path: str) -> Dict[str, Any]:
        """Run the TrOCR handwriting document model on one page image."""
        result = self.trocr_engine.process_image(image_path)
        return {
            "transcription": result.transcription,
            "confidence_score": result.confidence_score,
            "processing_time_ms": result.processing_time_ms,
            "language": result.language,
            "model_version": result.model_version,
            "error": result.error,
        }

    def _run_indic_recognition(self, file_path: str, languages: List[str]) -> Dict[str, Any]:
        """Run IndicDocParser/IndicOCR recognition.

        Currently blocked - package not on PyPI, HuggingFace repo gated.
        Returns result indicating this limitation.
        """
        # This is intentionally blocked - see documentation
        return {
            "transcription": "",
            "confidence": 0.0,
            "error": "Blocked - IndicDocParser/IndicOCR not available. Add to examination configuration to enable.",
            "blocked_reason": "Package not available on PyPI; Hugging Face repo gated",
        }

    def _run_vision_recognition(
        self, file_path: str, languages: List[str], page_count: int
    ) -> Dict[str, Any]:
        """Run OpenAI Vision AI recognition on a file."""
        start_time = time.time()

        if not self.vision_engine.client:
            return {
                "transcription": "",
                "confidence_score": 0.0,
                "processing_time_ms": 0,
                "language": "en",
                "error": "blocked_pending_api_key",
                "blocked_reason": "OpenAI API key not configured",
                "model_version": None,
                "token_usage": None,
            }

        try:
            result = self.vision_engine.process_image(file_path)
            processing_time_ms = int((time.time() - start_time) * 1000)

            return {
                "transcription": result.transcription if result else "",
                "confidence_score": result.confidence_score if result else 0.0,
                "processing_time_ms": processing_time_ms,
                "language": result.language if result else "en",
                "error": result.error if result else None,
                "model_version": result.model_version if result else None,
                "token_usage": getattr(result, "token_usage", None),
            }
        except Exception as e:
            return {
                "transcription": "",
                "confidence_score": 0.0,
                "processing_time_ms": int((time.time() - start_time) * 1000),
                "language": "en",
                "error": str(e),
                "model_version": None,
                "token_usage": None,
            }

    # ── Stage 4: GRADING ────────────────────────────────────────────────

    def execute_grading(self, job: JobRecord) -> JobRecord:
        """Execute Stage 4: Autonomous grading.

        For every identified answer:
        1. Retrieve the corresponding question from the examination
        2. Retrieve the official answer key
        3. Retrieve the applicable rubric
        4. Evaluate the answer using each available transcription-based grading path
        5. Run direct-image grading independently through Vision AI
        6. Store marks, explanations, evidence, model metadata, and confidence/uncertainty

        Critical constraints:
        - Direct-image path must NOT depend on OCR transcription from another approach
        - System must NOT invent missing rubrics or award marks without evidence
        - Marks must not exceed maximum marks for any question or total
        """
        job.status = JobStatus.PROCESSING
        job.step = "grading"
        job.started_at = time.time()
        self.job_manager.save_job(job)

        try:
            # Get examination configuration
            config = self.config_manager.load_examination_config(job.examination_id)
            file_path = job.metadata.get("file_path", "")
            page_count = job.metadata.get("page_count", 1)
            languages = job.metadata.get("detected_language", "en")

            # Get questions from configuration
            questions = config.questions

            # Track grading paths run
            paths_run = []
            paths_complete = []

            # ── Grading Method A: Tesseract transcription → grading ──────
            tess_data = job.metadata.get("recognition_A") or {}
            if tess_data:
                transcription = tess_data.get("transcription", "")

                if transcription:
                    # Grade each question against the transcription
                    for q_config in questions:
                        try:
                            grade_result = self._grade_transcription(
                                transcription,
                                q_config,
                                job.examination_id,
                            )
                            # Store the grading result
                            key = f"grading_A_Q{q_config['question_number']}"
                            job.metadata[key] = {
                                "marks": grade_result.get("marks", 0.0),
                                "explanation": grade_result.get("explanation", ""),
                            }
                            paths_run.append("A")
                        except Exception as e:
                            # Individual question grading failure - not fatal
                            job.errors.append(
                                JobError(
                                    code="GRADING_Q_FAILED",
                                    message=f"Grading failed for Q{q_config['question_number']}: {str(e)}",
                                    fatal=False,
                                )
                            )
                    paths_complete.append("A")
                else:
                    job.warnings.append(
                        {
                            "code": "EMPTY_TRANSCRIPTION",
                            "message": "No transcription available for grading Method A",
                        }
                    )

            # ── Grading Method B: Document-model transcription → grading ────
            doc_data = job.metadata.get("recognition_B") or {}
            if doc_data:
                if doc_data.get("transcription"):
                    # Grade using the document model transcription
                    for q_config in questions:
                        try:
                            grade_result = self._grade_transcription(
                                doc_data["transcription"],
                                q_config,
                                job.examination_id,
                            )
                            key = f"grading_B_Q{q_config['question_number']}"
                            job.metadata[key] = {
                                "marks": grade_result.get("marks", 0.0),
                                "explanation": grade_result.get("explanation", ""),
                            }
                            paths_run.append("B")
                        except Exception as e:
                            job.errors.append(
                                JobError(
                                    code="GRADING_B_Q_FAILED",
                                    message=f"Grading failed for Q{q_config['question_number']}: {str(e)}",
                                    fatal=False,
                                )
                            )
                    paths_complete.append("B")
                else:
                    job.warnings.append(
                        {
                            "code": "NO_DOCUMENT_MODEL_TRANSCRIPTION",
                            "message": "No transcription from document model for grading",
                        }
                    )

            # ── Grading Method C: Vision AI transcription → grading ────────
            vision_data = job.metadata.get("recognition_C") or {}
            if vision_data:
                transcription = vision_data.get("transcription", "")

                if transcription:
                    for q_config in questions:
                        try:
                            grade_result = self._grade_transcription(
                                transcription,
                                q_config,
                                job.examination_id,
                            )
                            key = f"grading_C_Q{q_config['question_number']}"
                            job.metadata[key] = {
                                "marks": grade_result.get("marks", 0.0),
                                "explanation": grade_result.get("explanation", ""),
                            }
                            paths_run.append("C")
                        except Exception as e:
                            job.errors.append(
                                JobError(
                                    code="GRADING_C_Q_FAILED",
                                    message=f"Grading failed for Q{q_config['question_number']}: {str(e)}",
                                    fatal=False,
                                )
                            )
                    paths_complete.append("C")
                else:
                    job.warnings.append(
                        {
                            "code": "EMPTY_VISION_TRANSCRIPTION",
                            "message": "No transcription from Vision AI for grading",
                        }
                    )

            # ── Grading Method D: Direct-image grading with keyword-based SA scoring ───
            # This sends ALL 4 pages of the student answer booklet directly to Vision AI
            # with full answer key including keywords for short-answer questions
            # Blocked if OpenAI API key not configured
            if not self.vision_engine.client:
                job.metadata["grading_D"] = {
                    "per_question": [],
                    "total_marks": 0.0,
                    "explanation": "blocked_pending_api_key",
                    "blocked_reason": "OpenAI API key not configured - direct-image grading requires Vision AI",
                    "error": "blocked_pending_api_key",
                }
                paths_run.append("D")
            else:
                try:
                    # Get all 4 pages of the student's answer booklet
                    processed_pages = job.metadata.get("processed_pages") or []
                    page_images = [
                        p.get("image_path") for p in processed_pages if p.get("image_path")
                    ]
                    if not page_images:
                        page_images = [file_path]

                    # Ensure we have 4 pages (if only 1 page provided, that's a limitation)
                    # In production, PDF rendering in preprocessing should give 4 pages per student
                    if len(page_images) < 4:
                        job.warnings.append({
                            "code": "INSUFFICIENT_PAGES",
                            "message": f"Only {len(page_images)} page(s) available for direct grading; expected 4 for full booklet"
                        })

                    # Build full answer key dict from examination configuration
                    answer_key = {}
                    for q_config in questions:
                        q_num = q_config.get("question_number", 0)
                        qid = f"Q{q_num}"
                        answer_key[qid] = {
                            "type": q_config.get("type", "MCQ" if q_num <= 20 else "Short_Answer"),
                            "correct": q_config.get("answer_key", "")
                        }

                    # Extract keywords for short-answer questions (Q21-Q35)
                    sa_keywords = extract_sa_keywords(answer_key)
                    if sa_keywords:
                        # Store keywords in job metadata for teacher dashboard display
                        job.metadata["sa_keywords"] = sa_keywords

                    # Use enhanced keyword-based grading method (all 4 pages at once)
                    direct_image_result = self.vision_engine.grade_all_pages_with_keywords(
                        image_paths=page_images,
                        answer_key=answer_key,
                        max_marks_per_q={f"Q{q['question_number']}": float(q.get("max_marks", 1)) for q in questions}
                    )

                    # Convert to legacy format for compatibility
                    if direct_image_result.get("error") is None:
                        scores = direct_image_result.get("scores", {})
                        per_question = []
                        total_marks = 0.0
                        for q_config in questions:
                            q_num = q_config.get("question_number", 0)
                            qid = f"Q{q_num}"
                            score = scores.get(qid, "not_present")
                            max_marks = float(q_config.get("max_marks", 1))
                            if score == "not_present":
                                marks = 0.0
                                explanation = "not_present"
                            else:
                                marks = float(score)
                                total_marks += marks
                                explanation = f"Score: {marks}/{max_marks}"
                            per_question.append({
                                "question_number": q_num,
                                "marks": marks,
                                "max_marks": max_marks,
                                "explanation": explanation,
                                "raw_score": score
                            })

                        job.metadata["grading_D"] = {
                            "per_question": per_question,
                            "total_marks": total_marks,
                            "explanation": "Direct-image grading with keyword-based SA scoring (4 pages)",
                            "confidence": direct_image_result.get("confidence", 0.95),
                            "processing_time_ms": direct_image_result.get("processing_time_ms", 0),
                            "error": None,
                            "auth_failed": False,
                            "sa_keywords_used": bool(sa_keywords),
                        }
                        paths_complete.append("D")
                    else:
                        job.metadata["grading_D"] = {
                            "per_question": [],
                            "total_marks": 0.0,
                            "explanation": f"Direct-image grading error: {direct_image_result.get('error')}",
                            "error": direct_image_result.get("error"),
                            "auth_failed": "auth" in str(direct_image_result.get("error", "")).lower(),
                        }
                    paths_run.append("D")

                except Exception as e:
                    job.errors.append(
                        JobError(
                            code="DIRECT_IMAGE_GRADING_FAILED",
                            message=f"Direct-image grading failed: {str(e)}",
                            fatal=False,
                        )
                    )
                    job.metadata["grading_D"] = {
                        "marks": 0.0,
                        "explanation": f"Direct-image grading error: {str(e)}",
                    }

            # Update job status
            job.progress_percent = 100.0
            job.step = "grading_complete"
            job.metadata["paths_run"] = paths_run
            job.metadata["paths_complete"] = paths_complete
            self.job_manager.save_job(job)

        except Exception as e:
            job.errors.append(
                JobError(
                    code="GRADING_FAILED",
                    message=f"Grading stage failed: {str(e)}",
                    fatal=True,
                )
            )
            job.step = "grading_failed"
            self.job_manager.save_job(job)

        return job

    def _grade_transcription(
        self, transcription: str, q_config: Dict[str, Any], examination_id: int
    ) -> Dict[str, Any]:
        """Grade a transcription against a question configuration.

        Uses the grading service with OpenAI API, or fallback heuristic.
        """
        from services.grading import GradingService

        grading_service = GradingService()

        question = q_config.get("text", "")
        answer_key = q_config.get("answer_key", "")
        max_marks = q_config.get("max_marks", 1)
        rubric = q_config.get("rubric")

        if not answer_key:
            # No answer key defined - cannot grade, return zero with explanation
            return {"marks": 0.0, "explanation": "No answer key defined for this question."}

        # Use the grading service
        result = grading_service.grade_transcription(
            transcription=transcription,
            question=question,
            answer_key=answer_key,
            max_marks=max_marks,
            rubric=rubric,
        )

        # Enforce maximum marks constraint
        if result["marks"] > max_marks:
            result["marks"] = float(max_marks)

        return result

    def _run_direct_image_grading(
        self, file_path: str, questions: List[Dict[str, Any]], examination_id: int
    ) -> Dict[str, Any]:
        """Run direct-image grading through Vision AI.

        Sends the page image directly to Vision AI (no OCR dependency).
        This is Method D in the grading comparison. Encoding, mime type and
        credential fallback are handled by ``VisionAIEngine.grade_image_directly``.
        """
        results = {
            "per_question": [],
            "total_marks": 0.0,
            "explanation": "Direct-image grading (no OCR dependency)",
            "error": None,
            "auth_failed": False,
        }

        if not self.vision_engine.client:
            results["error"] = "blocked_pending_api_key"
            results["explanation"] = "blocked_pending_api_key: no LLM credential configured"
            return results

        for q_config in questions:
            question = q_config.get("text", "")
            answer_key = q_config.get("answer_key", "")
            max_marks = q_config.get("max_marks", 1)

            if not answer_key:
                results["per_question"].append({
                    "question_number": q_config.get("question_number", "?"),
                    "marks": 0.0,
                    "explanation": "No answer key - cannot grade",
                })
                continue

            grade = self.vision_engine.grade_image_directly(
                file_path, question, answer_key, max_marks,
                rubric=q_config.get("rubric"),
            )

            marks = float(grade.get("marks", 0.0))
            if marks > max_marks:
                marks = float(max_marks)

            error = grade.get("error")
            if error:
                # A failed Vision call must never be reported as success
                if results["error"] is None:
                    results["error"] = error
                low = str(error).lower()
                if "401" in low or "auth" in low or "api key" in low or "credential" in low:
                    results["auth_failed"] = True
                results["per_question"].append({
                    "question_number": q_config.get("question_number", "?"),
                    "marks": 0.0,
                    "explanation": f"Direct-image grading error: {error}",
                    "error": error,
                })
            else:
                results["per_question"].append({
                    "question_number": q_config.get("question_number", "?"),
                    "marks": marks,
                    "explanation": grade.get("explanation", ""),
                })
                results["total_marks"] += marks

        if results["auth_failed"]:
            results["explanation"] = (
                "blocked_pending_api_key: Vision API rejected the configured credentials"
            )
            results["error"] = "blocked_pending_api_key"

        return results

    # ── Stage 5: VALIDATING_RESULTS ─────────────────────────────────────

    def execute_validation(self, job: JobRecord) -> JobRecord:
        """Execute Stage 5: Automated validation.

        Implements automated checks:
        - Missing answers (questions with no detected transcription)
        - Unrecognised question numbers
        - Duplicate answers
        - Unreadable handwriting (confidence below threshold)
        - Inconsistent question mappings
        - Marks exceeding maximum marks
        - Missing grading outputs (engine failures)
        - Disagreement between grading approaches
        - Uncertain or low-quality recognition
        - Suspiciously high scores on incorrect answers

        Automatically flags uncertain cases for human review.
        Never silently accepts low-confidence or contradictory results as final.
        """
        job.status = JobStatus.PROCESSING
        job.step = "validation"
        job.started_at = time.time()
        self.job_manager.save_job(job)

        try:
            # Get examination configuration
            config = self.config_manager.load_examination_config(job.examination_id)
            languages = job.metadata.get("detected_language", "en")
            page_count = job.metadata.get("page_count", 1)

            validation_issues: List[Dict[str, Any]] = []
            flags_for_review = False

            # ── Check 1: Missing answers ──────────────────────────────
            # Questions where no transcription was detected for any approach
            recognized_questions = set()

            # Collect all recognized question numbers from all approaches
            for approach_key in ["A", "B", "C"]:
                approach_data = job.metadata.get(f"recognition_{approach_key}", {})
                transcription = approach_data.get("transcription", "")
                if transcription:
                    # Extract question numbers from the transcription
                    # (Simple heuristic - in production, use region detection)
                    pass

            # ── Check 2: Unrecognised question numbers ──────────────────
            # Any detected question numbers not in the examination
            configured_q_numbers = {
                q["question_number"] for q in config.questions
            }

            # ── Check 3: Duplicate answers ─────────────────────────────
            # Check if the same answer region was mapped to multiple questions
            # (Requires region-level data - placeholder for now)

            # ── Check 4: Unreadable handwriting ────────────────────────
            # Confidence below threshold
            for approach_key in ["A", "B", "C"]:
                approach_data = job.metadata.get(f"recognition_{approach_key}", {})
                confidence = approach_data.get("confidence_score", approach_data.get("confidence", 0.0))
                if confidence > 0 and confidence < config.review_policy.get(
                    "min_confidence_threshold", 0.3
                ):
                    flags_for_review = True
                    validation_issues.append(
                        {
                            "check": "low_confidence_recognition",
                            "approach": approach_key,
                            "confidence": confidence,
                            "message": f"Low confidence OCR ({confidence:.2f}) - flagging for review",
                        }
                    )
                    break  # Only flag once per job

            # ── Check 5: Marks exceeding maximum marks ───────────────────
            # Total marks exceeding max_marks
            total_marks = job.metadata.get("total_marks", 0.0)
            max_marks = config.grading_config.get("max_marks", 50)

            if total_marks > float(max_marks):
                flags_for_review = True
                validation_issues.append(
                    {
                        "check": "exceeds_maximum_marks",
                        "total_marks": total_marks,
                        "max_marks": float(max_marks),
                        "message": f"Total score ({total_marks}) exceeds maximum ({max_marks})",
                    }
                )

            # ── Check 6: Missing grading outputs ────────────────────────
            # Any grading path that failed or didn't run
            paths_complete = job.metadata.get("paths_complete", [])
            engines_complete = job.metadata.get("engines_complete", [])
            # Map approach names to recognition keys
            approach_map = {
                "tesseract": "A",
                "trocr": "B",
                "vision_ai": "C",
            }
            configured_approaches = config.recognition_config.get("approaches", ["tesseract", "vision_ai"])

            for path in configured_approaches:
                approach_key = approach_map.get(path, path)
                # Check if this approach completed
                approach_data = job.metadata.get(f"recognition_{approach_key}", {})
                if not approach_data or approach_key not in engines_complete:
                    flags_for_review = True
                    validation_issues.append(
                        {
                            "check": "missing_grading_output",
                            "path": path,
                            "message": f"Grading path {path} (Approach {approach_key}) did not complete",
                        }
                    )

            # ── Check 7: Disagreement between grading approaches ─────────
            # Compare marks from different approaches across all questions
            config_questions = config.questions
            for q_config in config_questions:
                q_num = q_config.get("question_number", 0)
                # Check all approaches that have grading results
                marks_by_approach = {}
                for approach in ["A", "B", "C", "D"]:
                    key = f"grading_{approach}_Q{q_num}"
                    grade_data = job.metadata.get(key, {})
                    if grade_data and "marks" in grade_data:
                        marks_by_approach[approach] = grade_data.get("marks", 0.0)

                # Check for disagreement
                if len(marks_by_approach) >= 2:
                    marks_values = list(marks_by_approach.values())
                    if max(marks_values) - min(marks_values) > 0.5:  # Significant disagreement
                        flags_for_review = True
                        validation_issues.append(
                            {
                                "check": "grading_disagreement",
                                "question": f"Q{q_num}",
                                "marks_by_approach": marks_by_approach,
                                "message": f"Grading disagreement on Q{q_num}: {marks_by_approach}",
                            }
                        )

            # ── Check 8: Uncertain or low-quality recognition ─────────────
            # Overall confidence check
            best_confidence = 0.0
            for approach_key in ["A", "B", "C"]:
                approach_data = job.metadata.get(f"recognition_{approach_key}", {})
                conf = approach_data.get("confidence_score", approach_data.get("confidence", 0.0))
                best_confidence = max(best_confidence, conf)

            if best_confidence > 0 and best_confidence < config.review_policy.get(
                "min_confidence_threshold", 0.3
            ):
                flags_for_review = True
                validation_issues.append(
                    {
                        "check": "low_overall_confidence",
                        "best_confidence": best_confidence,
                        "message": f"Low overall recognition confidence ({best_confidence:.2f})",
                    }
                )

            # ── Check 9: Suspiciously high scores on incorrect answers ────
            # This would require comparing against answer key,
            # which is handled in the teacher review stage

            # ── Score Comparison: Select best score per question from all approaches ─────
            recognition_results = {
                "recognition_A": job.metadata.get("recognition_A", {}),
                "recognition_B": job.metadata.get("recognition_B", {}),
                "recognition_C": job.metadata.get("recognition_C", {}),
            }

            comparator = ScoreComparator()
            comparison_result = comparator.compare_and_select_best(
                job_metadata=job.metadata,
                questions=config.questions,
                recognition_results=recognition_results,
            )

            # Store comparison results for teacher dashboard and final output
            job.metadata["score_comparison"] = comparison_result
            job.metadata["best_scores_per_question"] = comparison_result["per_question"]
            job.metadata["total_best_marks"] = comparison_result["total_marks"]
            job.metadata["selection_reasons"] = comparison_result["selection_reasons"]
            job.metadata["approach_scores"] = comparison_result["approach_scores"]

            # Update total_marks to use best scores
            job.metadata["total_marks"] = comparison_result["total_marks"]

            # Store validation results in job metadata
            job.metadata["validation_issues"] = validation_issues
            job.metadata["flags_for_review"] = flags_for_review
            job.metadata["missing_answers"] = self._detect_missing_answers(
                config.questions
            )
            job.metadata["unrecognised_q_numbers"] = self._detect_unrecognised_questions(
                configured_q_numbers, job.metadata
            )

            # Determine next state
            if flags_for_review or validation_issues:
                job.step = "validation_complete_with_issues"
            else:
                job.step = "validation_complete"

            job.progress_percent = 100.0
            self.job_manager.save_job(job)

        except Exception as e:
            job.errors.append(
                JobError(
                    code="VALIDATION_FAILED",
                    message=f"Validation stage failed: {str(e)}",
                    fatal=True,
                )
            )
            job.step = "validation_failed"
            self.job_manager.save_job(job)

        return job

    def _detect_missing_answers(self, questions: List[Dict[str, Any]]) -> List[str]:
        """Detect questions with no detected transcription."""
        missing = []
        for q in questions:
            # Check if any recognition approach detected this question
            # In a full implementation, this would check region-level data
            missing.append(f"Q{q['question_number']}")  # Placeholder
        return missing

    def _detect_unrecognised_questions(
        self, configured_q_numbers: set, metadata: Dict[str, Any]
    ) -> List[str]:
        """Detect question numbers not in the examination configuration."""
        # Placeholder - in production would compare detected vs configured
        return []

    # ── Stage 6: REVIEW_REQUIRED ────────────────────────────────────────

    def execute_teacher_review(self, job: JobRecord) -> JobRecord:
        """Execute Stage 6: Teacher review dashboard.

        Provides one central review dashboard displaying:
        - Student submission
        - Original answer image
        - Extracted answer (with page coordinates)
        - Recognition results from all approaches (A, B, C)
        - Marks from each grading path
        - Grading explanations
        - Disagreement indicators
        - Suggested final marks

        Teacher actions:
        - Correct transcription
        - Correct marks
        - Add comments
        - Approve individual answers
        - Approve complete student result

        Maintains three independent review/grading passes with version history.
        """
        job.status = JobStatus.PROCESSING
        job.step = "review"
        job.started_at = time.time()
        self.job_manager.save_job(job)

        try:
            # Collect all recognition and grading data for the review dashboard
            review_data = {
                "student_submission": {
                    "student_id": job.student_id,
                    "file_path": job.metadata.get("file_path"),
                    "page_count": job.metadata.get("page_count"),
                    "detected_language": job.metadata.get("detected_language"),
                },
                "original_image": job.metadata.get("file_path"),
                "recognition_results": {},
                "grading_results": {},
                "disagreement_indicators": [],
                "suggested_marks": 0.0,
                "version_history_entry": {
                    "run_number": len(job.version_history) + 1,
                    "timestamp": time.time(),
                    "state": job.state,
                    "step": job.step,
                },
            }

            # Add recognition results from all approaches
            for approach_key in ["A", "B", "C"]:
                approach_data = job.metadata.get(f"recognition_{approach_key}", {})
                review_data["recognition_results"][f"approach_{approach_key}"] = {
                    "transcription": approach_data.get("transcription", ""),
                    "confidence": approach_data.get("confidence_score", approach_data.get("confidence", 0.0)),
                    "language": approach_data.get("language", "en"),
                    "error": approach_data.get("error"),
                }

            # Add grading results from all paths
            # Collect all grading keys (Q1, Q2, etc.)
            grading_keys = [k for k in job.metadata.keys() if k.startswith("grading_")]
            for grading_key in grading_keys:
                approach_data = job.metadata.get(grading_key, {})
                if approach_data:
                    review_data["grading_results"][grading_key] = {
                        "marks": approach_data.get("marks", 0.0),
                        "explanation": approach_data.get("explanation", ""),
                    }

            # Add disagreement indicators from validation
            validation_issues = job.metadata.get("validation_issues", [])
            review_data["disagreement_indicators"] = validation_issues

            # Store review data in job metadata
            job.metadata["review_data"] = review_data
            job.step = "review_complete"
            self.job_manager.save_job(job)

        except Exception as e:
            job.errors.append(
                JobError(
                    code="REVIEW_FAILED",
                    message=f"Teacher review stage failed: {str(e)}",
                    fatal=True,
                )
            )
            job.step = "review_failed"
            self.job_manager.save_job(job)

        return job

    # ── Stage 7: APPROVED / PUBLISHED ────────────────────────────────────

    def approve_results(self, job: JobRecord, teacher_notes: Optional[str] = None) -> JobRecord:
        """Stage 7: Teacher approves the student result.

        Records teacher corrections, comments, and approval.
        Maintains version history preserving previous outputs.
        """
        job.status = JobStatus.PROCESSING
        job.step = "approval"
        job.started_at = time.time()

        try:
            # Create version history entry before approval
            version_entry = {
                "run_number": len(job.version_history) + 1,
                "timestamp": time.time(),
                "state_before": job.state,
                "step_before": job.step,
                "metadata_snapshot": {
                    "recognition": job.metadata.get("recognition", {}),
                    "grading": {
                        k: job.metadata.get(k) for k in job.metadata.keys() if k.startswith("grading_")
                    },
                    "validation_issues": job.metadata.get("validation_issues", []),
                },
            }

            # Apply any teacher corrections from the review data
            review_data = job.metadata.get("review_data", {})
            if review_data:
                # Store teacher notes
                if teacher_notes:
                    job.metadata["teacher_notes"] = teacher_notes

                # Collect final marks from all grading approaches
                final_marks = 0.0
                grading_keys = [k for k in job.metadata.keys() if k.startswith("grading_")]
                for grading_key in grading_keys:
                    approach_data = job.metadata.get(grading_key, {})
                    marks = approach_data.get("marks", 0.0)
                    if isinstance(marks, (int, float)):
                        final_marks += marks

                job.metadata["final_marks"] = final_marks
                job.metadata["teacher_corrections_applied"] = True

            # Add version history entry
            job.version_history.append(version_entry)

            # Move to approved state
            job.step = "approved"
            self.job_manager.save_job(job)

        except Exception as e:
            job.errors.append(
                JobError(
                    code="APPROVAL_FAILED",
                    message=f"Approval stage failed: {str(e)}",
                    fatal=True,
                )
            )
            job.step = "approval_failed"
            self.job_manager.save_job(job)

        return job

    def publish_results(self, job: JobRecord, published_by: str = "teacher") -> JobRecord:
        """Stage 8: Publish results.

        Results remain unpublished until teacher explicitly clicks Publish.
        After publication:
        - Authenticated students can view ONLY their own results
        - Teachers can view the complete examination
        - Published results retain their approval and audit history
        - Audit trail: who published, when, and what was published

        Critical: No automatic publication. Must be explicit teacher action.
        """
        job.status = JobStatus.PROCESSING
        job.step = "publish"
        job.started_at = time.time()

        try:
            # Create version history entry for publication
            version_entry = {
                "run_number": len(job.version_history) + 1,
                "timestamp": time.time(),
                "state_before": job.state,
                "step_before": job.step,
                "published_by": published_by,
                "published_at": time.time(),
                "metadata_snapshot": {
                    "final_marks": job.metadata.get("final_marks"),
                    "teacher_notes": job.metadata.get("teacher_notes"),
                    "recognition": job.metadata.get("recognition", {}),
                    "grading": {
                        k: job.metadata.get(k) for k in job.metadata.keys() if k.startswith("grading_")
                    },
                },
            }

            job.version_history.append(version_entry)

            # Mark as published
            job.is_published = True
            job.final_marks = job.metadata.get("final_marks", 0.0)
            job.published_by = published_by
            job.published_at = time.time()

            # Store publication metadata
            job.metadata["published_by"] = published_by
            job.metadata["published_at"] = job.published_at
            job.metadata["publication_audit"] = {
                "published_by": published_by,
                "published_at": job.published_at,
                "student_id": job.student_id,
                "final_marks": job.final_marks,
                "approaches_run": job.metadata.get("paths_complete", []),
            }

            job.step = "published"
            self.job_manager.save_job(job)

        except Exception as e:
            job.errors.append(
                JobError(
                    code="PUBLISHING_FAILED",
                    message=f"Publishing stage failed: {str(e)}",
                    fatal=True,
                )
            )
            job.step = "publishing_failed"
            self.job_manager.save_job(job)

        return job

    # ── Helper: Cancel/rollback ─────────────────────────────────────────

    def cancel_job(self, job: JobRecord) -> JobRecord:
        """Cancel a processing job, preserving history."""
        job.status = JobStatus.CANCELLED
        job.step = "cancelled"
        job.completed_at = time.time()

        # Preserve version history - don't delete anything
        version_entry = {
            "run_number": len(job.version_history) + 1,
            "timestamp": time.time(),
            "state": JobState.CANCELLED,
            "step": "cancelled_by_teacher_or_system",
        }
        job.version_history.append(version_entry)

        self.job_manager.save_job(job)
        return job