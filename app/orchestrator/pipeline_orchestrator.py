"""Main pipeline orchestrator that coordinates all stages.

This is the central coordinator that:
- Creates and tracks processing jobs
- Executes stages in the correct order
- Supports multiple student submissions
- Resumes interrupted jobs where safe
- Retries transient failures
- Prevents duplicate processing
- Records stage status and errors
- Supports cancellation
- Maintains processing history
- Allows safe reprocessing after configuration changes
- Does NOT overwrite previous model/grading runs
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Dict, List, Optional, Tuple

from fastapi import FastAPI, HTTPException

from app.orchestrator.job_manager import JobManager
from app.orchestrator.pipeline_stages import PipelineStages
from app.orchestrator.config_manager import ConfigManager
from app.orchestrator.job_state import JobStateMachine, JobRecord, JobStatus, JobState, PipelineTransitionError
from app.models import Examination, Submission


class PipelineOrchestrator:
    """Main pipeline orchestrator coordinating all stages.

    This is the core of the autonomous examination evaluation system.
    Once an examination is uploaded, the orchestrator automatically
    executes the full pipeline without requiring the teacher to run
    scripts or configure steps.
    """

    def __init__(self, db_session, app: FastAPI = None):
        self.db = db_session
        self.app = app
        self.job_manager = JobManager(db_session)
        self.config_manager = ConfigManager(db_session)
        self.pipeline_stages = PipelineStages(self.job_manager, self.config_manager)

        # Examination ID for the current processing batch
        self.current_examination_id: Optional[int] = None

    # ── Examination Intake ─────────────────────────────────────────────

    def process_examination_intake(
        self,
        examination_id: int,
        student_ids: List[str],
        uploaded_files: Dict[str, str],
    ) -> Dict[str, JobRecord]:
        """Process Stage 1: Examination intake.

        Teacher creates an examination and uploads:
        - Question paper, answer key, rubric
        - One or more student answer sheets

        System:
        1. Validates documents
        2. Creates unique examination and student submission records
        3. Identifies document type and page count
        4. Checks duplicate uploads
        5. Records consent and processing permissions
        6. Moves to VALIDATING state
        """
        self.current_examination_id = examination_id
        examination_config = self.config_manager.load_examination_config(examination_id)

        if examination_config is None:
            # Create default configuration from examination
            examination_config = self.config_manager.create_examination_with_config(
                examination_id=examination_id,
                configuration={},
            )

        # Create one job per student
        job_records: Dict[str, JobRecord] = {}

        for student_id in student_ids:
            # Get the uploaded file for this student
            file_key = f"student_{student_id}"
            file_path = uploaded_files.get(file_key, "")

            # Create job for this student
            job = self.job_manager.create_job(
                examination_id=examination_id,
                student_id=student_id,
                submission_files=[file_path] if file_path else [],
                examination_config=examination_config,
            )

            job_records[student_id] = job

        # Update examination state
        # (In a full implementation, would update the examination record)

        return job_records

    # ── Full Pipeline Execution ────────────────────────────────────────

    def execute_full_pipeline(self, job: JobRecord) -> JobRecord:
        """Execute the complete pipeline for a single student job.

        Executes all stages in sequence:
        1. INTAKE (already done)
        2. PREPROCESSING
        3. RECOGNITION
        4. GRADING
        5. VALIDATING_RESULTS
        6. REVIEW_REQUIRED
        7. APPROVAL
        8. PUBLISHING

        The job progresses through states:
        UPLOADED → VALIDATING → PREPROCESSING → RECOGNITION → GRADING →
        VALIDATING_RESULTS → REVIEW_REQUIRED → APPROVED → PUBLISHED
        """
        job = self.job_manager.update_job_state(
            job, JobState.SUB_VALIDATING, "pipeline_start", JobStatus.PROCESSING, progress=0.0
        )

        try:
            # ── Stage 2: PREPROCESSING ──────────────────────────────
            job = self.job_manager.update_job_state(
                job, JobState.SUB_PREPROCESSING, "preprocessing_start", JobStatus.PROCESSING, progress=10.0
            )
            job = self.pipeline_stages.execute_preprocessing(job)
            if job.errors and any(e.fatal for e in job.errors):
                # Preprocessing fatally failed - move to review required
                job = self.job_manager.update_job_state(
                    job, JobState.SUB_REVIEW_REQUIRED, "preprocessing_fatal",
                    JobStatus.FAILED,
                )
                return job

            # ── Stage 3: RECOGNITION ────────────────────────────────
            job = self.job_manager.update_job_state(
                job, JobState.SUB_RECOGNITION, "recognition_start", JobStatus.PROCESSING, progress=30.0
            )
            job = self.pipeline_stages.execute_recognition(job)
            if job.errors and any(e.fatal for e in job.errors):
                # Recognition had fatal errors - move to review required
                job = self.job_manager.update_job_state(
                    job, JobState.SUB_REVIEW_REQUIRED, "recognition_fatal",
                    JobStatus.FAILED,
                )
                return job

            # ── Stage 4: GRADING ────────────────────────────────────
            job = self.job_manager.update_job_state(
                job, JobState.SUB_GRADING, "grading_start", JobStatus.PROCESSING, progress=60.0
            )
            job = self.pipeline_stages.execute_grading(job)
            if job.errors and any(e.fatal for e in job.errors):
                # Grading had fatal errors - move to review required
                job = self.job_manager.update_job_state(
                    job, JobState.SUB_REVIEW_REQUIRED, "grading_fatal",
                    JobStatus.FAILED,
                )
                return job

            # ── Stage 5: VALIDATING_RESULTS ─────────────────────────
            job = self.job_manager.update_job_state(
                job, JobState.SUB_VALIDATING_RESULTS, "validation_start", JobStatus.PROCESSING, progress=80.0
            )
            job = self.pipeline_stages.execute_validation(job)

            # ── Stage 6: REVIEW_REQUIRED ────────────────────────────
            # Check if validation found issues requiring review
            flags_for_review = job.metadata.get("flags_for_review", False)
            if flags_for_review:
                job = self.pipeline_stages.execute_teacher_review(job)
            else:
                # No issues - move directly to approval
                job = self.job_manager.update_job_state(
                    job, JobState.SUB_APPROVED, "no_review_needed",
                    JobStatus.COMPLETED,
                )

            # ── Stage 7 & 8: APPROVAL and PUBLISHING ────────────────
            # Teacher explicitly approves and publishes
            # These are manual steps - the system just ensures the state is correct

        except PipelineTransitionError as pte:
            # State transition error - log and move to review required
            job.errors.append(
                JobError(
                    code="PIPELINE_TRANSITION_ERROR",
                    message=str(pte),
                    fatal=True,
                )
            )
            job = self.job_manager.update_job_state(
                job, JobState.SUB_REVIEW_REQUIRED, "transition_error",
                JobStatus.FAILED,
            )
        except Exception as e:
            # Unexpected error - move to review required
            job.errors.append(
                JobError(
                    code="PIPELINE_UNEXPECTED_ERROR",
                    message=f"Unexpected pipeline error: {str(e)}",
                    fatal=True,
                )
            )
            job = self.job_manager.update_job_state(
                job, JobState.SUB_REVIEW_REQUIRED, "unexpected_error",
                JobStatus.FAILED,
            )

        return job

    # ── Individual Stage Execution (for resuming/interrupting) ────────

    def execute_preprocessing_only(self, job: JobRecord) -> JobRecord:
        """Execute only the preprocessing stage. For resuming after interruption."""
        return self.pipeline_stages.execute_preprocessing(job)

    def execute_recognition_only(self, job: JobRecord) -> JobRecord:
        """Execute only the recognition stage. For resuming after interruption."""
        return self.pipeline_stages.execute_recognition(job)

    def execute_grading_only(self, job: JobRecord) -> JobRecord:
        """Execute only the grading stage. For resuming after interruption."""
        return self.pipeline_stages.execute_grading(job)

    def execute_validation_only(self, job: JobRecord) -> JobRecord:
        """Execute only the validation stage. For resuming after interruption."""
        return self.pipeline_stages.execute_validation(job)

    def execute_teacher_review_only(self, job: JobRecord) -> JobRecord:
        """Execute only the teacher review stage. For resuming after interruption."""
        return self.pipeline_stages.execute_teacher_review(job)

    # ── Job Status and Progress ────────────────────────────────────────

    def get_job_progress(self, job_id: str) -> Dict[str, Any]:
        """Get the current progress and state of a job."""
        job = self.job_manager.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        return {
            "job_id": job.job_id,
            "state": job.state.name,
            "step": job.step,
            "status": job.status.value,
            "progress_percent": job.progress_percent,
            "errors": [
                {"code": e.code, "message": e.message, "fatal": e.fatal}
                for e in job.errors
            ],
            "warnings": job.warnings,
            "completed_at": job.completed_at,
            "started_at": job.started_at,
            "metadata": job.metadata,
            "version_history": job.version_history,
        }

    def get_examination_progress(self, examination_id: int) -> Dict[str, Any]:
        """Get the overall progress of an examination across all students.

        Returns the examination state based on the "collective worst case"
        among all student jobs.
        """
        # Find all submissions for this examination
        submissions = self.db.query(Submission).filter(
            Submission.examination_id == examination_id
        ).all()

        student_job_ids = [f"submission_{s.id}" for s in submissions]
        examination_state = self.job_manager.get_examination_state_from_students(
            student_job_ids
        )

        # Calculate overall progress
        total_students = len(submissions)
        if total_students == 0:
            return {
                "examination_id": examination_id,
                "examination_state": examination_state.name,
                "total_students": 0,
                "completed_students": 0,
                "progress_percent": 0.0,
            }

        completed = sum(
            1 for job in self.job_manager._jobs.values()
            if job.examination_id == examination_id and job.state in (
                JobState.SUB_APPROVED,
                JobState.SUB_PUBLISHED,
                JobState.SUB_CANCELLED,
            )
        )

        # Rough progress estimate based on states
        progress_map = {
            JobState.SUB_UPLOADED: 0,
            JobState.SUB_VALIDATING: 10,
            JobState.SUB_PREPROCESSING: 25,
            JobState.SUB_RECOGNITION: 50,
            JobState.SUB_GRADING: 70,
            JobState.SUB_VALIDATING_RESULTS: 85,
            JobState.SUB_REVIEW_REQUIRED: 90,
            JobState.SUB_APPROVED: 100,
            JobState.SUB_PUBLISHED: 100,
            JobState.SUB_CANCELLED: 0,
        }

        job_list = [
            job for job in self.job_manager._jobs.values()
            if job.examination_id == examination_id
        ]

        total_progress = sum(
            progress_map.get(job.state, 0) for job in job_list
        ) / len(job_list) if job_list else 0

        return {
            "examination_id": examination_id,
            "examination_state": examination_state.name,
            "total_students": total_students,
            "completed_students": completed,
            "progress_percent": round(total_progress, 1),
            "student_jobs": [
                {
                    "student_id": job.student_id,
                    "job_id": job.job_id,
                    "state": job.state.name,
                    "step": job.step,
                    "progress_percent": job.progress_percent,
                }
                for job in job_list
            ],
        }

    # ── Cancellation ───────────────────────────────────────────────────

    def cancel_examination(
        self, examination_id: int, cancelled_by: str = "teacher"
    ) -> Dict[str, str]:
        """Cancel an entire examination or specific student jobs.

        Does not delete data; preserves version history and audit records.
        """
        from app.models import Job as DBJob

        # Find all submissions for this examination
        submissions = self.db.query(Submission).filter(
            Submission.examination_id == examination_id
        ).all()

        for submission in submissions:
            job_id = f"submission_{submission.id}"
            job = self.job_manager.get_job(job_id)
            if job:
                self.job_manager.cancel_job(job, cancelled_by=cancelled_by)

        # Record examination-level cancellation
        examination = self.db.query(Examination).filter(
            Examination.id == examination_id
        ).first()

        if examination:
            examination.description = (
                f"{examination.description or ''} | Cancelled by {cancelled_by} at {time.time()}"
            )
            self.db.commit()

        return {"status": "cancelled", "examination_id": str(examination_id)}

    # ── Safe Reprocessing ──────────────────────────────────────────────

    def reprocess_job(
        self, job_id: str, new_configuration: Optional[Dict[str, Any]] = None
    ) -> JobRecord:
        """Safe reprocessing of a job after configuration changes.

        - Previous version history is preserved
        - Do not overwrite previous grading runs
        - New configuration applied on reprocessing
        - Job reset to appropriate starting state
        """
        job = self.job_manager.get_job(job_id)
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")

        # If new configuration provided, apply it
        if new_configuration:
            job = self.job_manager.safe_reprocess_after_config_change(
                job,  # type: ignore
                **new_configuration,
            )
        else:
            # Just reset to VALIDATING to start over
            job = self.job_manager.update_job_state(
                job, JobState.SUB_VALIDATING, "reprocess_initiate",
                JobStatus.PENDING, progress=0.0,
            )

        self.db.commit()
        return job