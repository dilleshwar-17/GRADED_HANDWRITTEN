"""Configuration manager for the autonomous pipeline.

Manages per-examination configuration storage and retrieval.
All processing parameters, model choices, and workflow rules are
stored per-examination, not hardcoded.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.orchestrator.examination_service import ExaminationService, ExaminationConfig


class ConfigManager:
    """Manages per-examination configuration.

    The configuration is examination-driven, meaning the same pipeline
    code can process any examination without code changes, as long as
    the examination has the proper configuration stored.
    """

    def __init__(self, db_session: Session):
        self.db = db_session
        self.examination_service = ExaminationService(db_session)

    def save_examination_config(self, examination_id: int, config: ExaminationConfig) -> ExaminationConfig:
        """Save examination configuration to the database.

        In a full implementation, this would store the configuration
        in a dedicated configuration table. For now, we use the
        existing examination and question tables.
        """
        # Update the examination with configuration-related fields
        exam = self.examination_service.get_examination(examination_id)
        if not exam:
            raise ValueError(f"Examination {examination_id} not found")

        # Store configuration-derived information
        # Questions with answer keys and rubrics are already stored
        # in the Question table

        return examination_config

    def load_examination_config(self, examination_id: int) -> Optional[ExaminationConfig]:
        """Load examination configuration from the database."""
        examination_config = self.examination_service.get_configuration(examination_id)
        return examination_config

    def update_examination_config(
        self,
        examination_id: int,
        **updates: Any,
    ) -> ExaminationConfig:
        """Update specific configuration fields for an examination.

        Supported update fields:
        - languages: List of OCR languages
        - max_marks: Total maximum marks
        - recognition_approaches: Which engines to run
        - grading_config: Grading parameters
        - review_policy: Review requirements
        - publishing_policy: Publication rules
        """
        examination_config = self.load_examination_config(examination_id)
        if not examination_config:
            raise ValueError(f"Configuration not found for examination {examination_id}")

        # Apply updates
        for key, value in updates.items():
            if hasattr(examination_config, key):
                setattr(examination_config, key, value)
            elif key in examination_config.__dict__:
                examination_config.__dict__[key] = value
            else:
                # Store as extra configuration metadata
                examination_config.metadata[key] = value

        # Save back to database
        self.examination_service.db.commit()
        self.db.refresh(examination_config)

        return examination_config

    def create_examination_with_config(
        self,
        exam_create: Any,  # ExaminationCreate schema
        configuration: Dict[str, Any],
    ) -> ExaminationConfig:
        """Create a new examination with full configuration.

        This is the recommended workflow for creating new examinations:
        1. Create the examination via the API
        2. Configure recognition, grading, review, and publishing settings
        3. The pipeline uses the configuration automatically
        """
        # First create the examination
        examination_config = self.examination_service.create_examination(exam_create)

        # Store additional configuration
        self.save_examination_config(examination_id=examination_config.id, config=configuration)

        return examination_config