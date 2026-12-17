"""Pydantic schemas for data validation and API documentation."""

from datetime import datetime
from typing import List, Optional, Any
from pydantic import BaseModel, Field

# === Examination ===
class QuestionBase(BaseModel):
    question_number: int
    text: str
    answer_key: str
    rubric: Optional[Any] = None
    max_marks: float

class QuestionCreate(QuestionBase):
    pass

class QuestionSchema(QuestionBase):
    id: int
    examination_id: int

    class Config:
        from_attributes = True

class ExaminationBase(BaseModel):
    title: str
    description: Optional[str] = None
    languages: List[str] = ["en"]
    max_marks: float = 100.0

class ExaminationCreate(ExaminationBase):
    questions: List[QuestionCreate]

class ExaminationSchema(ExaminationBase):
    id: int
    created_at: datetime
    questions: List[QuestionSchema]

    class Config:
        from_attributes = True

# === Submission ===
class SubmissionBase(BaseModel):
    student_id: str
    examination_id: int

class SubmissionCreate(SubmissionBase):
    pass

class SubmissionSchema(SubmissionBase):
    id: int
    file_path: str
    file_hash: str
    created_at: datetime
    is_published: int
    final_marks: Optional[float] = None
    teacher_notes: Optional[str] = None

    class Config:
        from_attributes = True

# === Grading Run ===
class GradingRunSchema(BaseModel):
    id: int
    submission_id: int
    run_number: int
    approach: str
    status: str
    transcription: Optional[str] = None
    marks: Optional[float] = None
    explanation: Optional[str] = None
    confidence_score: Optional[float] = None
    processing_time_ms: Optional[int] = None
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# === Teacher Revision ===
class TeacherRevisionCreate(BaseModel):
    grading_run_id: int
    revised_transcription: Optional[str] = None
    revised_marks: Optional[float] = None
    correction_notes: Optional[str] = None

class TeacherRevisionSchema(TeacherRevisionCreate):
    id: int
    teacher_id: str
    created_at: datetime

    class Config:
        from_attributes = True
