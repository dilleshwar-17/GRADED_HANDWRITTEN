"""Database model tests (in-memory SQLite)."""

import pytest

from app.models import (
    Examination,
    GradingRun,
    GradingRunStatus,
    Question,
    Submission,
    TeacherRevision,
)


class TestModels:
    def test_create_examination_with_questions(self, db_session):
        exam = Examination(
            title="Model Test",
            description="desc",
            languages=["eng"],
            max_marks=10,
        )
        exam.questions.append(Question(
            question_number=1,
            text="Q1",
            answer_key="A",
            max_marks=1,
        ))
        db_session.add(exam)
        db_session.commit()

        stored = db_session.query(Examination).first()
        assert stored.title == "Model Test"
        assert len(stored.questions) == 1

    def test_submission_defaults_unpublished(self, db_session):
        exam = Examination(title="E", max_marks=5)
        db_session.add(exam)
        db_session.commit()

        sub = Submission(
            examination_id=exam.id,
            student_id="anon",
            file_path="storage/originals/x.png",
            file_hash="abc123",
        )
        db_session.add(sub)
        db_session.commit()

        stored = db_session.query(Submission).first()
        assert stored.is_published == 0
        assert stored.final_marks is None

    def test_grading_runs_preserved_separately(self, db_session):
        exam = Examination(title="E", max_marks=5)
        db_session.add(exam)
        db_session.commit()
        sub = Submission(
            examination_id=exam.id, student_id="anon",
            file_path="p", file_hash="h",
        )
        db_session.add(sub)
        db_session.commit()

        for run_no, approach in [(1, "A_Tesseract"), (2, "C_VisionAI"), (3, "D_DirectImage")]:
            db_session.add(GradingRun(
                submission_id=sub.id,
                run_number=run_no,
                approach=approach,
                status=GradingRunStatus.COMPLETED,
            ))
        db_session.commit()

        runs = db_session.query(GradingRun).filter_by(submission_id=sub.id).all()
        assert len(runs) == 3
        assert {r.approach for r in runs} == {"A_Tesseract", "C_VisionAI", "D_DirectImage"}

    def test_teacher_revision_history_preserved(self, db_session):
        exam = Examination(title="E", max_marks=5)
        db_session.add(exam)
        db_session.commit()
        sub = Submission(
            examination_id=exam.id, student_id="anon",
            file_path="p", file_hash="h",
        )
        db_session.add(sub)
        db_session.commit()
        run = GradingRun(
            submission_id=sub.id, run_number=1,
            approach="A_Tesseract", status=GradingRunStatus.COMPLETED, marks=1.0,
        )
        db_session.add(run)
        db_session.commit()

        db_session.add(TeacherRevision(
            grading_run_id=run.id, teacher_id="teacher_default",
            revised_marks=0.5, correction_notes="partial credit",
        ))
        db_session.commit()

        revisions = db_session.query(TeacherRevision).all()
        assert len(revisions) == 1
        assert revisions[0].revised_marks == 0.5
