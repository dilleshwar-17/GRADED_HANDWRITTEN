"""Approach A: Tesseract OCR engine implementation.

Supports multi-language OCR on CPU, extracts confidence scores,
and handles processing time and errors gracefully without crashing.
"""

import os
import time
import pytesseract
from PIL import Image
from typing import List, Optional
from .base import BaseEngine, EngineOutput
from app.config import TESSERACT_CMD, TESSDATA_PREFIX, TESSDATA_DIRS

# Configure pytesseract command path and data directories
if os.path.exists(TESSERACT_CMD):
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


def _resolve_tessdata_dir() -> Optional[str]:
    """Find a tessdata directory that actually contains language data.

    An OS-level TESSDATA_PREFIX may point at an invalid directory, so we
    validate candidates in priority order instead of trusting the env var.
    """
    tesseract_home = os.path.dirname(TESSERACT_CMD)
    candidates = [
        TESSDATA_PREFIX,                       # configured value (if valid)
        os.path.join(tesseract_home, "tessdata"),  # standard install location
        os.path.join(str(__import__("app.config", fromlist=["BASE_DIR"]).BASE_DIR), "tessdata"),  # project tessdata
    ]
    for candidate in candidates:
        if candidate and os.path.isdir(candidate) and any(
            f.endswith(".traineddata") for f in os.listdir(candidate)
        ):
            return candidate
    return None


_tessdata_dir = _resolve_tessdata_dir()
# Set TESSDATA_PREFIX so tesseract can find language data
if _tessdata_dir:
    os.environ["TESSDATA_PREFIX"] = _tessdata_dir
# Add custom TESSDATA_DIRS if specified
if TESSDATA_DIRS:
    tesseract_dirs = ":".join(d for d in TESSDATA_DIRS if d and os.path.isdir(d))
    if tesseract_dirs:
        os.environ["TESSDATA_DIRS"] = tesseract_dirs

class TesseractEngine(BaseEngine):
    """Approach A: Tesseract OCR Engine."""

    @property
    def engine_id(self) -> str:
        return "tesseract"

    @property
    def version(self) -> str:
        try:
            # Convert packaging.version.Version to string for DB/JSON compatibility
            return str(pytesseract.get_tesseract_version())
        except Exception:
            return "5.x (unknown)"

    def process_image(self, image_path: str, languages: Optional[List[str]] = None) -> EngineOutput:
        """Processes an image using Tesseract OCR with specified languages."""
        start_time = time.time()
        languages = languages or ["eng"]
        lang_str = "+".join(languages)

        try:
            image = Image.open(image_path).convert("L")

            # Downscale very large scans: OCR cost grows with pixel count and
            # handwriting strokes survive ~1200 px width fine.
            max_width = int(os.environ.get("OCR_MAX_WIDTH", "1200"))
            if max_width and image.width > max_width:
                ratio = max_width / image.width
                image = image.resize((max_width, max(1, int(image.height * ratio))))

            # Extract text
            transcription = pytesseract.image_to_string(image, lang=lang_str)
            
            # Extract detailed data for confidence scores
            data = pytesseract.image_to_data(image, lang=lang_str, output_type=pytesseract.Output.DICT)
            
            # Calculate average confidence of valid words
            confidences = [c for c in data.get('conf', []) if c != -1]
            avg_confidence = float(sum(confidences) / len(confidences)) / 100.0 if confidences else 0.0

            processing_time_ms = int((time.time() - start_time) * 1000)

            return EngineOutput(
                transcription=transcription.strip(),
                confidence_score=max(0.0, min(1.0, avg_confidence)),
                raw_output={"data_keys": list(data.keys()), "word_count": len(confidences)},
                processing_time_ms=processing_time_ms,
                model_version=self.version,
                language=lang_str
            )

        except Exception as e:
            processing_time_ms = int((time.time() - start_time) * 1000)
            return EngineOutput(
                transcription="",
                confidence_score=0.0,
                processing_time_ms=processing_time_ms,
                model_version=self.version,
                error=str(e),
                language=lang_str
            )