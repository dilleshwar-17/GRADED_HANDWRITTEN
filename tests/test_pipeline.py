"""Pipeline integration tests (orchestrator stages with real engines)."""

import io
import os
import tempfile

import pytest
from PIL import Image


@pytest.fixture()
def image_path():
    img = Image.new("RGB", (400, 500), color="white")
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        img.save(tmp.name, format="PNG")
        path = tmp.name
    yield path
    os.unlink(path)


@pytest.fixture()
def orchestrator(db_session):
    from app.main import app
    from app.orchestrator.pipeline_orchestrator import PipelineOrchestrator
    return PipelineOrchestrator(db_session, app)


class TestPipelineStages:
    def test_preprocessing_tracks_missing_file(self, db_session):
        from app.orchestrator.job_manager import JobManager
        from app.orchestrator.config_manager import ConfigManager
        from app.orchestrator.pipeline_stages import PipelineStages
        from app.orchestrator.job_state import JobRecord, JobState, JobStatus

        stages = PipelineStages(JobManager(db_session), ConfigManager(db_session))
        job = JobRecord(
            job_id="t1", examination_id=1, student_id="s",
            submission_id="1", state=JobState.SUB_UPLOADED, status=JobStatus.PENDING,
            metadata={"file_path": "nonexistent.png"},
        )
        job = stages.execute_preprocessing(job)
        # Explicit failure state recorded, never silent
        assert any(e.code == "PREPROCESSING_FAILED" for e in job.errors)
        assert job.step == "preprocessing_failed"

    def test_preprocessing_image_file(self, db_session, image_path):
        from app.orchestrator.job_manager import JobManager
        from app.orchestrator.config_manager import ConfigManager
        from app.orchestrator.pipeline_stages import PipelineStages
        from app.orchestrator.job_state import JobRecord, JobState, JobStatus

        stages = PipelineStages(JobManager(db_session), ConfigManager(db_session))
        job = JobRecord(
            job_id="t2", examination_id=1, student_id="s",
            submission_id="1", state=JobState.SUB_UPLOADED, status=JobStatus.PENDING,
            metadata={"file_path": image_path},
        )
        job = stages.execute_preprocessing(job)
        page = job.metadata["processed_pages"][0]
        assert job.metadata["page_count"] == 1
        # Original is always preserved; a deskewed derivative may be used
        assert page["original_image_path"] == image_path
        assert os.path.exists(page["image_path"])

    def test_pdf_page_counting(self, db_session, dataset_dir):
        """pdfminer page counting on a real student PDF."""
        from app.orchestrator.job_manager import JobManager
        from app.orchestrator.config_manager import ConfigManager
        from app.orchestrator.pipeline_stages import PipelineStages

        stages = PipelineStages(JobManager(db_session), ConfigManager(db_session))
        pdf = os.path.join(dataset_dir, "Student_Pdf", "Student_1.pdf")
        if not os.path.exists(pdf):
            pytest.skip("Student_1.pdf not present")
        assert stages._count_pdf_pages(pdf) >= 1


class TestJobManager:
    def test_job_lifecycle(self, db_session):
        from app.orchestrator.job_manager import JobManager
        from app.orchestrator.examination_service import ExaminationConfig
        from app.orchestrator.job_state import JobState, JobStatus

        manager = JobManager(db_session)
        config = ExaminationConfig(
            examination_id=1, title="t", subject="s", description="d",
            max_marks=10, languages=["eng"], supported_question_types=["MCQ"],
            questions=[],
        )
        job = manager.create_job(1, "student", ["file.png"], config)
        assert job.state == JobState.SUB_UPLOADED

        job = manager.update_job_state(
            job, JobState.SUB_VALIDATING, "validate", JobStatus.PROCESSING, 10.0
        )
        assert job.state == JobState.SUB_VALIDATING
        assert manager.get_job(job.job_id) is job

    def test_cancel_preserves_history(self, db_session):
        from app.orchestrator.job_manager import JobManager
        from app.orchestrator.examination_service import ExaminationConfig

        manager = JobManager(db_session)
        config = ExaminationConfig(
            examination_id=1, title="t", subject="s", description="d",
            max_marks=10, languages=["eng"], supported_question_types=["MCQ"],
            questions=[],
        )
        job = manager.create_job(1, "student", [], config)
        job = manager.update_job_state(
            job, __import__("app.orchestrator.job_state", fromlist=["JobState"]).JobState.SUB_VALIDATING,
            "validate",
        )
        cancelled = manager.cancel_job(job, cancelled_by="teacher")
        assert cancelled.version_history, "cancel must record history"


class TestGradingWiring:
    """Regression: grading must read the flat recognition_A/B/C records."""

    def _job(self, metadata):
        from app.orchestrator.job_state import JobRecord, JobState, JobStatus
        return JobRecord(
            job_id="wiring", examination_id=1, student_id="s", submission_id="1",
            state=JobState.SUB_UPLOADED, status=JobStatus.PENDING,
            metadata=metadata,
        )

    def _stages(self, db_session):
        from app.orchestrator.job_manager import JobManager
        from app.orchestrator.config_manager import ConfigManager
        from app.orchestrator.pipeline_stages import PipelineStages
        return PipelineStages(JobManager(db_session), ConfigManager(db_session))

    def _seed_exam(self, db_session):
        from app.models import Examination, Question
        exam = Examination(title="Wire", languages=["eng"], max_marks=2)
        exam.questions.append(Question(
            question_number=1, text="Q1", answer_key="B", max_marks=1,
        ))
        db_session.add(exam)
        db_session.commit()
        return exam

    def test_approach_a_transcription_is_graded(self, db_session):
        exam = self._seed_exam(db_session)
        stages = self._stages(db_session)
        # Stub the grader to test the wiring, not the grading service
        stages._grade_transcription = lambda trans, q, eid: {"marks": 1.0, "explanation": f"graded '{trans}'"}

        job = self._job({
            "file_path": "x.png",
            "recognition_A": {"transcription": "The answer is B", "confidence": 0.9, "error": None},
        })
        job = stages.execute_grading(job)
        assert job.metadata["grading_A_Q1"]["marks"] == 1.0
        assert "The answer is B" in job.metadata["grading_A_Q1"]["explanation"]

    def test_approach_b_transcription_is_graded(self, db_session):
        exam = self._seed_exam(db_session)
        stages = self._stages(db_session)
        stages._grade_transcription = lambda trans, q, eid: {"marks": 0.5, "explanation": f"graded '{trans}'"}

        job = self._job({
            "file_path": "x.png",
            "recognition_B": {"transcription": "handwriting text", "confidence": 0.4, "error": None},
        })
        job = stages.execute_grading(job)
        assert job.metadata["grading_B_Q1"]["marks"] == 0.5

    def test_default_approaches_include_document_model(self, db_session):
        stages = self._stages(db_session)
        job = self._job({"file_path": "x.png"})
        assert "trocr" in stages._get_configured_approaches(job)
