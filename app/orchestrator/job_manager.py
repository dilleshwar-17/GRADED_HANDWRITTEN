"""Job manager for the autonomous pipeline.

Handles job creation, tracking, cancellation, resume, and version history.
Supports multiple student submissions within an examination,
with independent progress and the examination-level state reflecting
the "collective worst case" among all students.

Job records are maintained in-memory (JobRecord dataclass) during pipeline
execution. They are not persisted to the database - instead, the database
models (Submission, GradingRun, TeacherRevision) persist the actual data.
"""

from __future__ import annotations

import hashlib
import time
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.orchestrator.job_state import (
    JobRecord,
    JobState,
    JobStatus,
    JobError,
    PipelineTransitionError,
    JobStateMachine,
)
from app.orchestrator.examination_service import ExaminationService, ExaminationConfig


class JobManager:
    """Manages the lifecycle of processing jobs.

    Responsibilities:
    - Create new jobs for examinations and students
    - Track job state through the pipeline
    - Support cancellation and resume
    - Maintain version history (never overwrite previous runs)
    - Compute examination-level state from student states
    - Safe reprocessing after configuration changes
    """

    def __init__(self, db_session: Session):
        self.db = db_session
        # In-memory job store - maps job_id to JobRecord
        self._jobs: Dict[str, JobRecord] = {}

    def create_job(
        self,
        examination_id: int,
        student_id: Optional[str],
        submission_files: List[str],
        examination_config: Optional[ExaminationConfig] = None,
    ) -> JobRecord:
        """Create a new processing job for an examination submission.

        Args:
            examination_id: The examination ID
            student_id: The student identifier (can be None for batch processing)
            submission_files: List of uploaded file paths/hashes
            examination_config: Examination configuration (created if not provided)

        Returns:
            JobRecord: The newly created job
        """
        # Generate unique job ID
        job_id = f"job_{examination_id}_{student_id or 'batch'}_{int(time.time())}_{hashlib.sha256(str(time.time()).encode()).hexdigest()[:8]}"

        # Create examination config if not provided
        if examination_config is None:
            examination_service = ExaminationService(self.db)
            examination_config = examination_service.get_configuration(examination_id)

        # Create the job record
        job = JobRecord(
            job_id=job_id,
            examination_id=examination_id,
            student_id=student_id,
            submission_id=submission_files[0] if submission_files else None,
            state=JobState.SUB_UPLOADED,
            status=JobStatus.PENDING,
            step="initial_upload",
            metadata={
                "submission_files": submission_files,
                "examination_config": {
                    "title": examination_config.title,
                    "max_marks": examination_config.max_marks,
                    "languages": examination_config.languages,
                    "questions": [q["question_number"] for q in examination_config.questions],
                },
            },
        )

        # Store in memory
        self._jobs[job_id] = job

        return job

    def get_job(self, job_id: str) -> Optional[JobRecord]:
        """Retrieve a job by ID from the in-memory store."""
        return self._jobs.get(job_id)

    def save_job(self, job: JobRecord) -> JobRecord:
        """Save a job to the in-memory store."""
        self._jobs[job.job_id] = job
        return job

    def update_job_state(
        self,
        job: JobRecord,
        new_state: JobState,
        new_step: str,
        new_status: JobStatus = JobStatus.PROCESSING,
        progress: float = 0.0,
        errors: Optional[List[JobError]] = None,
        warnings: Optional[List[Dict[str, str]]] = None,
    ) -> JobRecord:
        """Update a job's state with proper transition validation.

        Validates the transition before applying it.
        """
        # Validate state transition
        current_state = job.state
        if not JobStateMachine.validate_transition(current_state, new_state, new_step):
            raise PipelineTransitionError(
                f"Invalid transition from {current_state} to {new_state} at step: {new_step}"
            )

        # Update the job
        job.state = new_state
        job.step = new_step
        job.status = new_status
        job.progress_percent = progress
        if errors:
            job.errors.extend(errors)
        if warnings:
            job.warnings.extend(warnings)

        # Set timestamps on appropriate transitions
        if new_state == JobState.SUB_PREPROCESSING and not job.started_at:
            job.started_at = time.time()
        elif new_state in (
            JobState.SUB_APPROVED,
            JobState.SUB_PUBLISHED,
            JobState.SUB_CANCELLED,
        ) and not job.completed_at:
            job.completed_at = time.time()

        # Save to in-memory store
        self._jobs[job.job_id] = job
        return job

    def add_error(self, job: JobRecord, error: JobError) -> JobRecord:
        """Add an error to a job and save."""
        job.errors.append(error)
        self._jobs[job.job_id] = job
        return job

    def add_warning(self, job: JobRecord, code: str, message: str) -> JobRecord:
        """Add a warning to a job."""
        job.warnings.append({"code": code, "message": message})
        self._jobs[job.job_id] = job
        return job

    def resume_job(self, job: JobRecord) -> JobRecord:
        """Resume a previously interrupted or cancelled job.

        Resumes from the last completed stage, skipping already-completed steps.
        Preserves all previous version history.
        """
        # Check the version history to determine where to resume
        if not job.version_history:
            # No history - start from UPLOADED
            job = self.update_job_state(
                job, JobState.SUB_UPLOADED, "initial_upload", JobStatus.PENDING
            )
            return job

        # Look at the last version history entry to determine the last completed state
        last_entry = job.version_history[-1]
        last_state = last_entry.get("state", JobState.SUB_UPLOADED)

        # Resume from the appropriate state
        resume_map = {
            JobState.SUB_UPLOADED: JobState.SUB_VALIDATING,
            JobState.SUB_VALIDATING: JobState.SUB_PREPROCESSING,
            JobState.SUB_PREPROCESSING: JobState.SUB_RECOGNITION,
            JobState.SUB_RECOGNITION: JobState.SUB_GRADING,
            JobState.SUB_GRADING: JobState.SUB_VALIDATING_RESULTS,
            JobState.SUB_VALIDATING_RESULTS: JobState.SUB_REVIEW_REQUIRED,
            JobState.SUB_REVIEW_REQUIRED: JobState.SUB_APPROVED,
            JobState.SUB_APPROVED: JobState.SUB_PUBLISHED,
        }

        resume_target = resume_map.get(last_state, JobState.SUB_VALIDATING)

        job = self.update_job_state(
            job, resume_target, f"resumed_from_{last_state}", JobStatus.PROCESSING,
            progress=50.0,
        )

        # Add a warning about the resume
        job.warnings.append(
            {
                "code": "JOB_RESUMED",
                "message": f"Job resumed from {last_state} state",
            }
        )
        self._jobs[job.job_id] = job
        return job

    def cancel_job(self, job: JobRecord, cancelled_by: str = "system") -> JobRecord:
        """Cancel a processing job, preserving history and partial results."""
        job = self.update_job_state(
            job, JobState.SUB_CANCELLED, "cancelled_by_user", JobStatus.CANCELLED,
        )

        # Add cancellation record
        job.version_history.append(
            {
                "run_number": len(job.version_history) + 1,
                "timestamp": time.time(),
                "cancelled_by": cancelled_by,
                "step": "job_cancelled",
            }
        )

        self._jobs[job.job_id] = job
        return job

    def get_examination_state_from_students(
        self, student_job_ids: List[str]
    ) -> JobState:
        """Determine the examination state based on all student job states.

        The examination state reflects the "collective worst case":
        - If any student is still processing → PROCESSING
        - If any student needs review → REVIEW
        - If all students approved → APPROVED
        - If all students published → PUBLISHED
        """
        student_states: Dict[str, JobState] = {}

        for job_id in student_job_ids:
            job = self.get_job(job_id)
            if job:
                student_states[job_id] = job.state

        return JobStateMachine.get_examination_state(student_states)

    def safe_reprocess_after_config_change(
        self, job: JobRecord, new_configuration: ExaminationConfig
    ) -> JobRecord:
        """Safe reprocessing after an examination configuration change.

        - Previous version history is preserved
        - Do not overwrite previous grading runs
        - New configuration applied on reprocessing
        - Job reset to a appropriate starting state
        """
        # Preserve version history - document the config change
        config_change_entry = {
            "run_number": len(job.version_history) + 1,
            "timestamp": time.time(),
            "configuration_change": {
                "previous": {
                    "languages": job.metadata.get("examination_config", {}).get(
                        "languages"
                    ),
                    "max_marks": job.metadata.get("examination_config", {}).get("max_marks"),
                },
                "new": {
                    "languages": new_configuration.languages,
                    "max_marks": new_configuration.max_marks,
                },
            },
        }

        job.version_history.append(config_change_entry)

        # Reset job to VALIDATING state with new configuration
        job = self.update_job_state(
            job, JobState.SUB_VALIDATING, "reprocess_after_config", JobStatus.PENDING,
            progress=0.0,
        )

        # Update metadata with new configuration
        job.metadata["examination_config"] = {
            "title": new_configuration.title,
            "max_marks": new_configuration.max_marks,
            "languages": new_configuration.languages,
            "questions": [q["question_number"] for q in new_configuration.questions],
        }

        self._jobs[job.job_id] = job
        return job

    def get_all_jobs_for_examination(self, examination_id: int) -> List[JobRecord]:
        """Get all jobs for a given examination."""
        return [
            job for job in self._jobs.values()
            if job.examination_id == examination_id
        ]

    def get_all_jobs(self) -> List[JobRecord]:
        """Get all jobs."""
        return list(self._jobs.values())

    def clear_jobs(self) -> None:
        """Clear all jobs (for testing)."""
        self._jobs.clear()