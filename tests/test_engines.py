"""Recognition engine tests using generated images."""

import os
import tempfile

import pytest
from PIL import Image, ImageDraw, ImageFont


@pytest.fixture()
def text_image():
    """Image containing rendered text."""
    img = Image.new("RGB", (600, 200), color="white")
    draw = ImageDraw.Draw(img)
    draw.text((20, 60), "The answer is B", fill="black")
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        img.save(tmp.name, format="PNG")
        path = tmp.name
    yield path
    os.unlink(path)


class TestTesseractEngine:
    def test_engine_id_and_version(self):
        from engines.tesseract import TesseractEngine
        engine = TesseractEngine()
        assert engine.engine_id == "tesseract"
        # version must be a plain string (regression: packaging Version crashed SQLite)
        assert isinstance(engine.version, str)

    def test_process_image_returns_output_without_crashing(self, text_image):
        from engines.tesseract import TesseractEngine
        engine = TesseractEngine()
        result = engine.process_image(text_image, languages=["eng"])
        # Must always return a structured output, never raise
        assert 0.0 <= result.confidence_score <= 1.0
        assert isinstance(result.processing_time_ms, int)

    def test_invalid_image_path_returns_error_not_exception(self):
        from engines.tesseract import TesseractEngine
        engine = TesseractEngine()
        result = engine.process_image("does_not_exist.png", languages=["eng"])
        assert result.error is not None
        assert result.transcription == ""

    def test_unavailable_language_reports_error(self, text_image):
        from engines.tesseract import TesseractEngine
        engine = TesseractEngine()
        result = engine.process_image(text_image, languages=["xx_not_a_lang"])
        assert result.error is not None


class TestVisionEngine:
    def test_blocked_without_api_key(self, text_image):
        from engines.vision_ai import VisionAIEngine
        engine = VisionAIEngine(api_key=None)
        engine.client = None
        result = engine.process_image(text_image)
        # Must report the missing key explicitly - never silently fabricate output
        assert result.error is not None
        assert result.transcription == ""

    def test_direct_grading_blocked_without_api_key(self, text_image):
        from engines.vision_ai import VisionAIEngine
        engine = VisionAIEngine(api_key=None)
        engine.client = None
        result = engine.grade_image_directly(text_image, "q", "A", 1)
        assert result["marks"] == 0.0
        assert "error" in result

    def test_encode_image_returns_valid_mime_and_jpeg(self, text_image):
        """Regression: raw bytes were mislabelled as image/jpeg.

        The encoder must always return a mime type matching the payload,
        re-encoded as a real decodable image (PNG input -> JPEG output).
        """
        import base64
        import io

        from PIL import Image

        from engines.vision_ai import VisionAIEngine

        engine = VisionAIEngine(api_key=None)
        mime, b64 = engine._encode_image(text_image)

        assert mime == "image/jpeg"
        raw = base64.b64decode(b64)
        img = Image.open(io.BytesIO(raw))
        assert img.format == "JPEG"

    def test_encode_image_rejects_non_image(self, tmp_path):
        """A PDF (or any non-image) must fail cleanly instead of being sent."""
        import pytest

        from engines.vision_ai import VisionAIEngine

        fake_pdf = tmp_path / "fake.pdf"
        fake_pdf.write_bytes(b"%PDF-1.4 not really an image")
        engine = VisionAIEngine(api_key=None)
        with pytest.raises(Exception):
            engine._encode_image(str(fake_pdf))


class TestTrOCREngine:
    def test_identity(self):
        from engines.trocr import TrOCREngine
        engine = TrOCREngine()
        assert engine.engine_id == "trocr"
        assert isinstance(engine.version, str)

    def test_missing_model_returns_error_not_exception(self, text_image, monkeypatch):
        """An unavailable model must produce a structured error, never a crash."""
        from engines.trocr import TrOCREngine
        monkeypatch.setenv("HF_HUB_OFFLINE", "1")  # fail fast, no network retry
        engine = TrOCREngine(model_name="nonexistent/model-that-cannot-exist")
        result = engine.process_image(text_image)
        assert result.error is not None
        assert result.transcription == ""

    def test_line_segmentation_on_blank_page(self):
        from engines.trocr import TrOCREngine
        from PIL import Image
        blank = Image.new("RGB", (300, 400), color="white")
        assert TrOCREngine._segment_lines(blank) == []

    def test_line_segmentation_finds_lines(self, text_image):
        from engines.trocr import TrOCREngine
        from PIL import Image
        img = Image.open(text_image)
        lines = TrOCREngine._segment_lines(img)
        assert len(lines) >= 1
