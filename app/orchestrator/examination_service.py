"""Examination service for creating and managing examinations.

Configuration-driven: All processing parameters, model choices, and
workflow rules are stored per-examination, not hardcoded.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.models import Examination, Question
from app.schemas import ExaminationCreate, QuestionSchema


@dataclass
class ExaminationConfig:
    """Per-examination configuration stored in the database.

    This is the reusable configuration that allows the same pipeline
    to process any examination without code changes.
    """

    examination_id: int
    title: str
    subject: str
    description: str
    max_marks: int
    languages: List[str]
    supported_question_types: List[str]  # MCQ, Short_Answer, Essay, etc.

    # Question definitions with answer keys and rubrics
    questions: List[Dict[str, Any]] = field(default_factory=list)

    # Recognition configuration
    recognition_config: Dict[str, Any] = field(default_factory=dict)

    # Grading configuration
    grading_config: Dict[str, Any] = field(default_factory=dict)

    # Review policy
    review_policy: Dict[str, Any] = field(default_factory=dict)

    # Publishing policy
    publishing_policy: Dict[str, Any] = field(default_factory=dict)

    # Processing settings
    sequential_processing: bool = True  # CPU-only, 16GB RAM safety
    max_concurrent_students: int = 1


class ExaminationService:
    """Service for creating and managing examinations.

    Handles examination CRUD, configuration storage, and validation.
    All processing parameters are examination-level, not hardcoded.
    """

    def __init__(self, db_session: Session):
        self.db = db_session

    def create_examination(self, exam_create: ExaminationCreate) -> Examination:
        """Create a new examination with questions and configuration."""
        db_exam = Examination(
            title=exam_create.title,
            description=exam_create.description,
            languages=exam_create.languages or ["en"],
            max_marks=exam_create.max_marks or 50,
        )
        self.db.add(db_exam)
        self.db.commit()
        self.db.refresh(db_exam)

        # Create questions with answer keys and rubrics
        for q in exam_create.questions:
            db_question = Question(
                examination_id=db_exam.id,
                question_number=q.question_number,
                text=q.text,
                answer_key=q.answer_key,
                rubric=q.rubric,
                max_marks=q.max_marks,
            )
            self.db.add(db_question)

        self.db.commit()
        self.db.refresh(db_exam)
        return db_exam

    def get_examination(self, examination_id: int) -> Optional[Examination]:
        """Retrieve an examination by ID."""
        from app.models import Examination as ExamModel
        return self.db.query(ExamModel).filter(ExamModel.id == examination_id).first()

    def get_configuration(self, examination_id: int) -> ExaminationConfig:
        """Get the reusable configuration for an examination."""
        exam = self.get_examination(examination_id)
        if not exam:
            raise ValueError(f"Examination {examination_id} not found")

        # Extract questions from the examination
        questions = []
        for q in exam.questions:
            questions.append({
                "id": q.id,
                "question_number": q.question_number,
                "text": q.text,
                "answer_key": q.answer_key,
                "rubric": q.rubric,
                "max_marks": q.max_marks,
                "type": self._detect_question_type(q.text),
            })

        # Build recognition config from examination languages
        recognition_config = {
            "languages": exam.languages or ["eng"],
            "approaches": ["tesseract", "trocr", "vision_ai"],
        }

        # Build grading config
        grading_config = {
            "max_marks": exam.max_marks,
            "default_rubric": "Grade based on accuracy and completeness.",
        }

        # Build review policy
        review_policy = {
            "require_teacher_approval": True,
            "min_confidence_threshold": 0.3,
            "flag_uncertain_results": True,
        }

        # Build publishing policy
        publishing_policy = {
            "auto_publish": False,
            "require_explicit_publish": True,
            "student_view_own_only": True,
        }

        return ExaminationConfig(
            examination_id=examination_id,
            title=exam.title,
            subject=exam.description or "Unknown",
            description=exam.description or "",
            max_marks=exam.max_marks,
            languages=exam.languages or ["en"],
            supported_question_types=["MCQ", "Short_Answer"],
            questions=questions,
            recognition_config=recognition_config,
            grading_config=grading_config,
            review_policy=review_policy,
            publishing_policy=publishing_policy,
        )

    def _detect_question_type(self, question_text: str) -> str:
        """Detect question type from text - extensible heuristic."""
        text_lower = question_text.lower().strip()
        if text_lower.startswith("which of the following") or "select the most appropriate" in text_lower:
            return "MCQ"
        if any(kw in text_lower for kw in ["calculate", "explain", "describe", "justify"]):
            return "Short_Answer"
        return "MCQ"  # Default

    def validate_examination(self, examination_id: int) -> Tuple[bool, List[str]]:
        """Validate an examination has required components.

        Returns (is_valid, list_of_issues).
        """
        exam = self.get_examination(examination_id)
        if not exam:
            return False, ["Examination not found"]

        issues = []

        # Check has questions
        if not exam.questions:
            issues.append("No questions defined")

        # Check has answer keys
        for q in exam.questions:
            if not q.answer_key:
                issues.append(f"Question Q{q.question_number} has no answer key")

        # Check has maximum marks
        if exam.max_marks is None or exam.max_marks <= 0:
            issues.append("No maximum marks defined")

        # Check has supported languages
        if not exam.languages:
            issues.append("No languages defined")

        return len(issues) == 0, issues

    def add_question(self, examination_id: int, question_data: Dict[str, Any]) -> Question:
        """Add a question to an existing examination."""
        from app.models import Question as QuestionModel, Examination as ExamModel

        exam = self.db.query(ExamModel).filter(ExamModel.id == examination_id).first()
        if not exam:
            raise ValueError(f"Examination {examination_id} not found")

        db_question = QuestionModel(
            examination_id=examination_id,
            question_number=question_data.get("question_number", len(exam.questions) + 1),
            text=question_data.get("text", ""),
            answer_key=question_data.get("answer_key", ""),
            rubric=question_data.get("rubric"),
            max_marks=question_data.get("max_marks", 1),
        )
        self.db.add(db_question)
        self.db.commit()
        self.db.refresh(db_question)
        return db_question