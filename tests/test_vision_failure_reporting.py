"""Regression tests: failed Vision calls must never be reported as success."""

import os
import tempfile

import pytest
from PIL import Image


@pytest.fixture()
def image_path():
    img = Image.new("RGB", (120, 160), color="white")
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        img.save(tmp.name, format="PNG")
        path = tmp.name
    yield path
    os.unlink(path)


class _FailingCompletions:
    def create(self, **kwargs):
        raise Exception("Error code: 401 - Incorrect API key provided")


class _FailingClient:
    chat = type("Chat", (), {"completions": _FailingCompletions()})()


class TestDirectImageFailureReporting:
    def test_auth_failure_is_not_reported_as_completed(self, db_session, image_path):
        """Regression: direct-image grading used to record status=completed
        with marks=0 when the API key was rejected."""
        from app.orchestrator.job_manager import JobManager
        from app.orchestrator.config_manager import ConfigManager
        from app.orchestrator.pipeline_stages import PipelineStages

        stages = PipelineStages(JobManager(db_session), ConfigManager(db_session))
        # Inject failing credentials - replace BOTH the primary client and
        # the fallback pool so no real API call can happen during the test.
        from app.llm import Credential
        failing = _FailingClient()
        stages.vision_engine.client = failing
        stages.vision_engine._candidates = [Credential("test", failing)]

        questions = [{
            "question_number": 1,
            "text": "Q1",
            "answer_key": "A",
            "max_marks": 1,
            "rubric": None,
        }]
        result = stages._run_direct_image_grading(image_path, questions, examination_id=1)

        assert result["error"] == "blocked_pending_api_key"
        assert result["auth_failed"] is True
        assert "blocked_pending_api_key" in result["explanation"]
        assert all(q["marks"] == 0.0 for q in result["per_question"])

    def test_no_client_is_marked_blocked(self, db_session, image_path):
        from app.orchestrator.job_manager import JobManager
        from app.orchestrator.config_manager import ConfigManager
        from app.orchestrator.pipeline_stages import PipelineStages

        stages = PipelineStages(JobManager(db_session), ConfigManager(db_session))
        stages.vision_engine.client = None
        stages.vision_engine._candidates = []

        result = stages._run_direct_image_grading(
            image_path, [{"question_number": 1, "text": "Q", "answer_key": "A", "max_marks": 1}],
            examination_id=1,
        )
        # Without a client nothing is graded - never fabricated marks
        assert result["total_marks"] == 0.0
