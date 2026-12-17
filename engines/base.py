"""Base class for all recognition engines (Tesseract, IndicDoc, Vision AI).

Standardizes the output format and provides common utilities.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime

@dataclass
class EngineOutput:
    """Standardized output from a recognition engine."""
    transcription: str
    confidence_score: float = 0.0
    raw_output: Optional[Dict[str, Any]] = None
    processing_time_ms: int = 0
    model_version: str = "unknown"
    error: Optional[str] = None
    language: str = "en"

class BaseEngine(ABC):
    """Abstract base class for recognition engines."""

    @abstractmethod
    def process_image(self, image_path: str, languages: Optional[list] = None) -> EngineOutput:
        """Processes an image and returns standardized transcription output."""
        pass

    @property
    @abstractmethod
    def engine_id(self) -> str:
        """Unique identifier for the engine (e.g. 'tesseract', 'vision_ai')."""
        pass

    @property
    @abstractmethod
    def version(self) -> str:
        """Version of the engine/model."""
        pass
