"""Grading service tests (heuristic path, no API key required)."""

import pytest

from services.grading import GradingService


@pytest.fixture()
def service():
    # Force the heuristic path regardless of environment
    svc = GradingService(api_key=None)
    svc.client = None
    return svc


class TestHeuristicGrading:
    def test_exact_key_match_gets_full_marks(self, service):
        result = service.grade_transcription(
            transcription="The answer is B for this question",
            question="Which option?",
            answer_key="B",
            max_marks=1,
        )
        assert result["marks"] == 1.0
        assert "heuristic" in result["explanation"].lower()

    def test_nonempty_wrong_answer_gets_half_marks(self, service):
        result = service.grade_transcription(
            transcription="Something unrelated",
            question="Which option?",
            answer_key="B",
            max_marks=2,
        )
        assert result["marks"] == 1.0

    def test_empty_transcription_gets_zero(self, service):
        result = service.grade_transcription(
            transcription="",
            question="Which option?",
            answer_key="B",
            max_marks=2,
        )
        assert result["marks"] == 0.0

    def test_case_insensitive_match(self, service):
        result = service.grade_transcription(
            transcription="answer: b",
            question="q",
            answer_key="B",
            max_marks=1,
        )
        assert result["marks"] == 1.0


class TestMarksBounds:
    """Marks must never exceed the configured maximum."""

    def test_pipeline_clamps_marks(self):
        from app.orchestrator.pipeline_stages import PipelineStages
        # The clamping helper enforces marks <= max_marks
        # (tested indirectly via _grade_transcription)
        q_config = {"text": "q", "answer_key": "A", "max_marks": 1, "rubric": None}
        stages = PipelineStages.__new__(PipelineStages)  # no engines needed
        result = stages._grade_transcription("A", q_config, examination_id=1)
        assert result["marks"] <= 1.0
