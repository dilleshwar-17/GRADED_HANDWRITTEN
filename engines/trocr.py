"""Approach B: handwriting-aware document model via TrOCR.

Uses microsoft/trocr-base-handwritten (a transformer trained for handwritten
text recognition) through transformers, on CPU.

Design notes:
- Lazy loading: the model is only loaded on first use (16 GB RAM machine).
- Line segmentation: TrOCR is a line-level model, so full pages are split
  into text lines with a horizontal projection before recognition.
- Confidence is the mean token probability of the generated sequence - a
  real model signal, not a made-up constant.
- Every failure returns EngineOutput(error=...) instead of raising.

Script support: the model is Latin-script handwriting. It is NOT an Indic
handwriting model - that limitation is reported, not hidden.
"""

from __future__ import annotations

import time
from typing import List, Optional

import numpy as np
from PIL import Image

from .base import BaseEngine, EngineOutput

DEFAULT_MODEL = "microsoft/trocr-base-handwritten"
# Bound runtime on a 16 GB CPU-only machine (~24 s per line measured):
MAX_LINES = int(__import__("os").environ.get("TROCR_MAX_LINES", "12"))
MIN_LINE_HEIGHT = 8


class TrOCREngine(BaseEngine):
    """Approach B: handwriting-aware document model (TrOCR, CPU)."""

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or DEFAULT_MODEL
        self._processor = None
        self._model = None
        self._load_error: Optional[str] = None

    # ── identity ────────────────────────────────────────────────────
    @property
    def engine_id(self) -> str:
        return "trocr"

    @property
    def version(self) -> str:
        return self.model_name

    # ── lazy model loading ─────────────────────────────────────────
    def _ensure_loaded(self) -> bool:
        if self._model is not None:
            return True
        if self._load_error is not None:
            return False
        try:
            import torch
            from transformers import TrOCRProcessor, VisionEncoderDecoderModel

            self._processor = TrOCRProcessor.from_pretrained(self.model_name)
            self._model = VisionEncoderDecoderModel.from_pretrained(self.model_name)
            self._model.eval()
            self._torch = torch
            return True
        except Exception as exc:  # model missing, DLL blocked, OOM, ...
            self._load_error = f"{type(exc).__name__}: {exc}"
            return False

    # ── line segmentation ─────────────────────────────────────────
    @staticmethod
    def _segment_lines(image: Image.Image) -> List[Image.Image]:
        """Split a page into text-line crops using horizontal projection."""
        gray = np.array(image.convert("L"))
        # Ink = dark pixels
        ink = (gray < 160).astype(np.uint8)
        if ink.mean() < 0.0005:    # blank page
            return []

        rows = ink.sum(axis=1)
        threshold = max(2, rows.max() * 0.02)

        lines = []
        in_line = False
        start = 0
        for y, value in enumerate(rows):
            if value > threshold and not in_line:
                in_line, start = True, y
            elif value <= threshold and in_line:
                in_line = False
                if y - start >= MIN_LINE_HEIGHT:
                    lines.append((start, y))
        if in_line and len(rows) - start >= MIN_LINE_HEIGHT:
            lines.append((start, len(rows)))

        crops = []
        for top, bottom in lines[:MAX_LINES]:
            pad = 4
            crop = image.crop((0, max(0, top - pad), image.width, min(image.height, bottom + pad)))
            crops.append(crop)
        return crops

    # ── recognition ───────────────────────────────────────────────
    def _recognize_batch(self, crops: List[Image.Image]) -> tuple[List[str], List[float]]:
        """Run TrOCR on a batch of line crops in ONE forward/generate call."""
        torch = self._torch
        images = [c.convert("RGB") for c in crops]
        pixel_values = self._processor(images=images, return_tensors="pt").pixel_values

        with torch.no_grad():
            outputs = self._model.generate(
                pixel_values,
                max_length=64,
                output_scores=True,
                return_dict_in_generate=True,
            )

        texts = self._processor.batch_decode(outputs.sequences, skip_special_tokens=True)

        confidences: List[float] = []
        try:
            transition = self._model.compute_transition_scores(
                outputs.sequences, outputs.scores, normalize_logits=True
            )
            confidences = [
                max(0.0, min(1.0, float(torch.exp(row.mean()).item())))
                for row in transition
            ]
        except Exception:
            confidences = [0.0] * len(texts)

        return [t.strip() for t in texts], confidences

    def process_image(self, image_path: str, languages: Optional[list] = None) -> EngineOutput:
        """Recognise handwritten text in an image (page or line)."""
        start_time = time.time()

        if not self._ensure_loaded():
            return EngineOutput(
                transcription="",
                confidence_score=0.0,
                processing_time_ms=0,
                model_version=self.model_name,
                error=f"document model unavailable: {self._load_error}",
            )

        try:
            image = Image.open(image_path).convert("RGB")

            # Cap the working size for CPU tractability
            if image.width > 1600:
                ratio = 1600 / image.width
                image = image.resize((1600, int(image.height * ratio)))

            crops = self._segment_lines(image) or [image]

            # Batched recognition - one model call per page
            texts, confidences = self._recognize_batch(crops)
            pairs = [(t, c) for t, c in zip(texts, confidences) if t]

            processing_time_ms = int((time.time() - start_time) * 1000)

            return EngineOutput(
                transcription="\n".join(t for t, _ in pairs),
                confidence_score=(sum(c for _, c in pairs) / len(pairs)) if pairs else 0.0,
                raw_output={"lines": len(crops), "recognised_lines": len(pairs)},
                processing_time_ms=processing_time_ms,
                model_version=self.model_name,
                language="latin-script",
            )

        except Exception as exc:
            processing_time_ms = int((time.time() - start_time) * 1000)
            return EngineOutput(
                transcription="",
                confidence_score=0.0,
                processing_time_ms=processing_time_ms,
                model_version=self.model_name,
                error=f"{type(exc).__name__}: {exc}",
            )
