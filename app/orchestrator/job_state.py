"""Job state machine for the autonomous pipeline.

Tracks the state of each processing job through the pipeline stages.
Supports individual student submissions within an examination,
with independent progress and the examination-level state reflecting
the "collective worst case" among all students.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Tuple


class JobState(Enum):
    """Pipeline state machine states."""

    # Examination-level states
    EXAM_DRAFT = auto()
    EXAM_VALIDATING = auto()
    EXAM_PROCESSING = auto()
    EXAM_REVIEW = auto()
    EXAM_APPROVED = auto()
    EXAM_PUBLISHED = auto()

    # Submission-level states (detailed state machine)
    SUB_UPLOADED = auto()
    SUB_VALIDATING = auto()
    SUB_PREPROCESSING = auto()
    SUB_RECOGNITION = auto()
    SUB_GRADING = auto()
    SUB_VALIDATING_RESULTS = auto()
    SUB_REVIEW_REQUIRED = auto()
    SUB_APPROVED = auto()
    SUB_PUBLISHED = auto()
    SUB_CANCELLED = auto()


class JobStatus(Enum):
    """Job completion status within a state."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class JobError:
    """Recorded error information."""

    code: str
    message: str
    fatal: bool = False
    stage: str = ""
    step: str = ""


@dataclass
class StageProgress:
    """Progress tracking within a stage."""

    engines_run: List[str] = field(default_factory=list)
    engines_complete: List[str] = field(default_factory=list)
    last_error: Optional[JobError] = None

    paths_run: List[str] = field(default_factory=list)
    paths_complete: List[str] = field(default_factory=list)
    last_error: Optional[JobError] = None


@dataclass
class JobRecord:
    """Persistent job record stored in the database."""

    job_id: str
    examination_id: int
    student_id: Optional[str]
    submission_id: Optional[str]

    # State
    state: JobState
    status: JobStatus
    step: str = ""

    # Progress
    progress_percent: float = 0.0
    stage_progress: Dict[str, StageProgress] = field(default_factory=dict)

    # Error tracking
    errors: List[JobError] = field(default_factory=list)
    warnings: List[Dict[str, str]] = field(default_factory=list)

    # Timestamps
    created_at: float = field(default_factory=lambda: __import__("time").time())
    started_at: Optional[float] = None
    completed_at: Optional[float] = None

    # Version history
    version_history: List[Dict[str, Any]] = field(default_factory=list)

    # Metadata
    metadata: Dict[str, Any] = field(default_factory=dict)


class PipelineTransitionError(Exception):
    """Raised when an invalid state transition is attempted."""

    pass


class JobStateMachine:
    """State machine enforcing valid pipeline transitions.

    Rules:
    - Individual submissions progress independently through states
    - Examination state reflects the "worst case" among students
    - Never mark entire examination failed because one student's document fails
    - Cancellation/resume supported at any stage
    """

    # Valid transitions for submission-level states
    SUBMISSION_TRANSITIONS = {
        JobState.SUB_UPLOADED: {JobState.SUB_VALIDATING, JobState.SUB_CANCELLED},
        JobState.SUB_VALIDATING: {JobState.SUB_PREPROCESSING, JobState.SUB_REVIEW_REQUIRED, JobState.SUB_CANCELLED},
        JobState.SUB_PREPROCESSING: {JobState.SUB_RECOGNITION, JobState.SUB_REVIEW_REQUIRED, JobState.SUB_CANCELLED},
        JobState.SUB_RECOGNITION: {JobState.SUB_GRADING, JobState.SUB_REVIEW_REQUIRED, JobState.SUB_CANCELLED},
        JobState.SUB_GRADING: {JobState.SUB_VALIDATING_RESULTS, JobState.SUB_REVIEW_REQUIRED, JobState.SUB_CANCELLED},
        JobState.SUB_VALIDATING_RESULTS: {JobState.SUB_REVIEW_REQUIRED, JobState.SUB_CANCELLED},
        JobState.SUB_REVIEW_REQUIRED: {JobState.SUB_APPROVED, JobState.SUB_VALIDATING_RESULTS, JobState.SUB_CANCELLED},
        JobState.SUB_APPROVED: {JobState.SUB_PUBLISHED, JobState.SUB_VALIDATING_RESULTS, JobState.SUB_CANCELLED},
        JobState.SUB_PUBLISHED: {JobState.SUB_CANCELLED},  # Can only be cancelled
        JobState.SUB_CANCELLED: set(),  # Terminal state
    }

    # Valid transitions for examination-level states
    EXAM_TRANSITIONS = {
        JobState.EXAM_DRAFT: {JobState.EXAM_VALIDATING},
        JobState.EXAM_VALIDATING: {JobState.EXAM_PROCESSING, JobState.EXAM_DRAFT},
        JobState.EXAM_PROCESSING: {JobState.EXAM_REVIEW, JobState.EXAM_VALIDATING},
        JobState.EXAM_REVIEW: {JobState.EXAM_APPROVED, JobState.EXAM_VALIDATING},
        JobState.EXAM_APPROVED: {JobState.EXAM_PUBLISHED, JobState.EXAM_REVIEW},
        JobState.EXAM_PUBLISHED: set(),  # Terminal state
    }

    @staticmethod
    def can_transition(current: JobState, target: JobState, level: str = "submission") -> bool:
        """Check if a state transition is valid."""
        if level == "submission":
            return target in JobStateMachine.SUBMISSION_TRANSITIONS.get(current, set())
        elif level == "examination":
            return target in JobStateMachine.EXAM_TRANSITIONS.get(current, set())
        return False

    @staticmethod
    def get_examination_state(student_states: Dict[str, JobState]) -> JobState:
        """Determine examination state based on all student job states.

        The examination state reflects the "collective worst case":
        - If any student is still processing, examination is in EXAM_PROCESSING
        - If any student needs review, examination enters EXAM_REVIEW state
        - If all students approved, can move to EXAM_APPROVED
        - If all students published, examination is EXAM_PUBLISHED
        """
        if not student_states:
            return JobState.EXAM_DRAFT

        # Check for terminal states first
        if all(s == JobState.SUB_PUBLISHED for s in student_states.values()):
            return JobState.EXAM_PUBLISHED

        if all(s == JobState.SUB_APPROVED for s in student_states.values()):
            return JobState.EXAM_APPROVED

        # Check for review-required students
        if any(s == JobState.SUB_REVIEW_REQUIRED for s in student_states.values()):
            return JobState.EXAM_REVIEW

        # Check for students in processing states
        processing_states = {
            JobState.SUB_UPLOADED, JobState.SUB_VALIDATING, JobState.SUB_PREPROCESSING,
            JobState.SUB_RECOGNITION, JobState.SUB_GRADING, JobState.SUB_VALIDATING_RESULTS
        }
        if any(s in processing_states for s in student_states.values()):
            return JobState.EXAM_PROCESSING

        # Check for validating states
        validating_states = {JobState.SUB_UPLOADED, JobState.SUB_VALIDATING}
        if any(s in validating_states for s in student_states.values()):
            return JobState.EXAM_VALIDATING

        return JobState.EXAM_PROCESSING  # Default/fallback

    @staticmethod
    def validate_transition(current: JobState, target: JobState, step: str = "") -> bool:
        """Validate a transition with optional step context."""
        allowed = JobStateMachine.SUBMISSION_TRANSITIONS.get(current, set())
        if target not in allowed:
            raise PipelineTransitionError(
                f"Invalid transition from {current} to {target} at step: {step}"
            )
        return True