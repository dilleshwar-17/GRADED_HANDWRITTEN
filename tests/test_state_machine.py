"""Pipeline state-machine tests."""

import pytest

from app.orchestrator.job_state import (
    JobState,
    JobStateMachine,
    PipelineTransitionError,
)


class TestSubmissionTransitions:
    def test_happy_path_transitions_are_valid(self):
        path = [
            JobState.SUB_UPLOADED,
            JobState.SUB_VALIDATING,
            JobState.SUB_PREPROCESSING,
            JobState.SUB_RECOGNITION,
            JobState.SUB_GRADING,
            JobState.SUB_VALIDATING_RESULTS,
            JobState.SUB_REVIEW_REQUIRED,
            JobState.SUB_APPROVED,
            JobState.SUB_PUBLISHED,
        ]
        for current, target in zip(path, path[1:]):
            assert JobStateMachine.can_transition(current, target), (
                f"{current} -> {target} should be allowed"
            )

    def test_cannot_skip_stages(self):
        assert not JobStateMachine.can_transition(
            JobState.SUB_UPLOADED, JobState.SUB_GRADING
        )

    def test_cannot_unpublish_without_review(self):
        assert not JobStateMachine.can_transition(
            JobState.SUB_PUBLISHED, JobState.SUB_APPROVED
        )

    def test_published_is_terminal_except_cancel(self):
        assert JobStateMachine.can_transition(
            JobState.SUB_PUBLISHED, JobState.SUB_CANCELLED
        )
        assert not JobStateMachine.can_transition(
            JobState.SUB_PUBLISHED, JobState.SUB_REVIEW_REQUIRED
        )

    def test_invalid_transition_raises(self):
        with pytest.raises(PipelineTransitionError):
            JobStateMachine.validate_transition(
                JobState.SUB_UPLOADED, JobState.SUB_PUBLISHED, "illegal_skip"
            )


class TestExaminationState:
    def test_empty_is_draft(self):
        assert JobStateMachine.get_examination_state({}) == JobState.EXAM_DRAFT

    def test_all_published(self):
        states = {"a": JobState.SUB_PUBLISHED, "b": JobState.SUB_PUBLISHED}
        assert JobStateMachine.get_examination_state(states) == JobState.EXAM_PUBLISHED

    def test_review_takes_priority_over_processing(self):
        states = {"a": JobState.SUB_GRADING, "b": JobState.SUB_REVIEW_REQUIRED}
        assert JobStateMachine.get_examination_state(states) == JobState.EXAM_REVIEW

    def test_one_failure_does_not_fail_examination(self):
        # A cancelled student must not prevent others from progressing
        states = {
            "a": JobState.SUB_CANCELLED,
            "b": JobState.SUB_GRADING,
        }
        exam_state = JobStateMachine.get_examination_state(states)
        assert exam_state in (JobState.EXAM_PROCESSING, JobState.EXAM_REVIEW)
