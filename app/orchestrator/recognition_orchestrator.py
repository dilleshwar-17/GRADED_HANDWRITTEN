"""Parallel recognition orchestrator for running all 3 recognition engines concurrently.

This module coordinates Tesseract (A), TrOCR (B), and Vision AI (C) engines
in parallel to maximize throughput while maintaining independence between approaches.
"""

from __future__ import annotations

import asyncio
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional

from app.orchestrator.job_state import JobRecord
from engines.tesseract import TesseractEngine
from engines.trocr import TrOCREngine
from engines.vision_ai import VisionAIEngine


class RecognitionOrchestrator:
    """Orchestrates parallel execution of all recognition engines."""

    def __init__(self):
        self.tesseract_engine = TesseractEngine()
        self.trocr_engine = TrOCREngine()
        self.vision_engine = VisionAIEngine()

    def run_all_recognitions(
        self,
        job: JobRecord,
        languages: Optional[List[str]] = None,
        page_count: int = 1,
    ) -> Dict[str, Any]:
        """Run all 3 recognition approaches in parallel.

        Args:
            job: Job record containing preprocessed page images
            languages: OCR languages to use (default: ["eng"])
            page_count: Number of pages in the document

        Returns:
            Dict with "recognition_A", "recognition_B", "recognition_C" keys,
            each containing EngineOutput-compatible dict
        """
        if languages is None:
            languages = ["eng"]

        processed_pages = job.metadata.get("processed_pages") or []
        page_images = [p.get("image_path") for p in processed_pages if p.get("image_path")]
        if not page_images:
            file_path = job.metadata.get("file_path", "")
            page_images = [file_path] if file_path else []

        # Run all three engines in parallel using ThreadPoolExecutor
        # (Vision AI is I/O-bound, Tesseract/TrOCR are CPU-bound)
        with ThreadPoolExecutor(max_workers=3) as executor:
            # Submit all three tasks
            future_a = executor.submit(self._run_tesseract_all_pages, page_images, languages, page_count)
            future_b = executor.submit(self._run_trocr_all_pages, page_images)
            future_c = executor.submit(self._run_vision_ai_all_pages, page_images, languages, page_count)

            # Wait for all to complete
            recognition_a = future_a.result()
            recognition_b = future_b.result()
            recognition_c = future_c.result()

        return {
            "recognition_A": recognition_a,
            "recognition_B": recognition_b,
            "recognition_C": recognition_c,
        }

    def _run_tesseract_all_pages(
        self, page_images: List[str], languages: List[str], page_count: int
    ) -> Dict[str, Any]:
        """Run Tesseract OCR on all pages."""
        start_time = time.time()
        page_outputs = []

        try:
            for page_no, page_image in enumerate(page_images, start=1):
                result = self.tesseract_engine.process_image(page_image, languages=languages)
                processing_time_ms = int((time.time() - start_time) * 1000)

                page_outputs.append({
                    "page_number": page_no,
                    "transcription": result.transcription if result else "",
                    "confidence_score": result.confidence_score if result else 0.0,
                    "processing_time_ms": processing_time_ms,
                    "language": result.language if result else "eng",
                    "error": result.error if result else None,
                })

            combined_transcription = "\n".join(
                p["transcription"] for p in page_outputs if p["transcription"]
            )
            confidences = [p["confidence_score"] for p in page_outputs if p["confidence_score"] > 0]
            errors = [p["error"] for p in page_outputs if p["error"]]

            return {
                "transcription": combined_transcription,
                "confidence": (sum(confidences) / len(confidences)) if confidences else 0.0,
                "confidence_score": (sum(confidences) / len(confidences)) if confidences else 0.0,
                "processing_time_ms": sum(p["processing_time_ms"] for p in page_outputs),
                "language": "+".join(languages),
                "error": "; ".join(errors) if errors else None,
                "pages": page_outputs,
            }
        except Exception as e:
            return {
                "transcription": "",
                "confidence": 0.0,
                "confidence_score": 0.0,
                "processing_time_ms": int((time.time() - start_time) * 1000),
                "language": "eng",
                "error": str(e),
            }

    def _run_trocr_all_pages(self, page_images: List[str]) -> Dict[str, Any]:
        """Run TrOCR handwriting model on pages (limited to first N pages)."""
        import os
        start_time = time.time()
        trocr_max_pages = int(os.environ.get("TROCR_MAX_PAGES", "1"))
        page_outputs = []

        try:
            for page_no, page_image in enumerate(page_images[:trocr_max_pages], start=1):
                result = self.trocr_engine.process_image(page_image)
                page_outputs.append({
                    "page_number": page_no,
                    "transcription": result.transcription,
                    "confidence_score": result.confidence_score,
                    "processing_time_ms": result.processing_time_ms,
                    "language": result.language,
                    "model_version": result.model_version,
                    "error": result.error,
                })

            texts = [p["transcription"] for p in page_outputs if p["transcription"]]
            confidences = [p["confidence_score"] for p in page_outputs if p["confidence_score"] > 0]
            errors = [p["error"] for p in page_outputs if p["error"]]

            return {
                "transcription": "\n".join(texts),
                "confidence": (sum(confidences) / len(confidences)) if confidences else 0.0,
                "confidence_score": (sum(confidences) / len(confidences)) if confidences else 0.0,
                "processing_time_ms": sum(p["processing_time_ms"] for p in page_outputs),
                "language": "latin-script",
                "model_version": self.trocr_engine.version,
                "error": "; ".join(errors) if errors else None,
                "blocked_reason": "document model unavailable" if not texts and errors else None,
                "pages": page_outputs,
            }
        except Exception as e:
            return {
                "transcription": "",
                "confidence": 0.0,
                "confidence_score": 0.0,
                "processing_time_ms": int((time.time() - start_time) * 1000),
                "language": "latin-script",
                "error": str(e),
            }

    def _run_vision_ai_all_pages(
        self, page_images: List[str], languages: List[str], page_count: int
    ) -> Dict[str, Any]:
        """Run Vision AI transcription on pages."""
        start_time = time.time()

        if not self.vision_engine.client:
            return {
                "transcription": "",
                "confidence": 0.0,
                "confidence_score": 0.0,
                "processing_time_ms": 0,
                "language": "en",
                "error": "blocked_pending_api_key",
                "blocked_reason": "OpenAI API key not configured",
                "model_version": None,
                "token_usage": None,
            }

        try:
            # Use process_images for multi-page transcription
            result = self.vision_engine.process_images(page_images)
            processing_time_ms = int((time.time() - start_time) * 1000)

            return {
                "transcription": result.transcription if result else "",
                "confidence": result.confidence_score if result else 0.0,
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
                "confidence": 0.0,
                "confidence_score": 0.0,
                "processing_time_ms": int((time.time() - start_time) * 1000),
                "language": "en",
                "error": str(e),
                "model_version": None,
                "token_usage": None,
            }


def run_all_recognitions(
    job: JobRecord,
    languages: Optional[List[str]] = None,
    page_count: int = 1,
) -> Dict[str, Any]:
    """Convenience function to run all recognitions from a JobRecord.

    This is the main entry point used by pipeline_stages.execute_recognition().
    """
    orchestrator = RecognitionOrchestrator()
    return orchestrator.run_all_recognitions(job, languages, page_count)