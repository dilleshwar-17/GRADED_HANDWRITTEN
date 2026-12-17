"""SQLAlchemy models for the handwritten answer sheet evaluation system.

SQLite is used for local MVP; PostgreSQL for future scaling.
All grading runs (1, 2, 3) are stored separately to maintain auditability.
Original documents are preserved immutably with hashes.
"""

from datetime import datetime
from enum import Enum
from typing import List, Optional
from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    DateTime,
    ForeignKey,
    JSON,
    Enum as SQLEnum,
    Text,
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()

class UserRole(str, Enum):
    TEACHER = "teacher"
    STUDENT = "student"
    ADMIN = "admin"

class GradingRunStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    REVIEWED = "reviewed"
    APPROVED = "approved"

class Examination(Base):
    __tablename__ = "examinations"

    id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    languages = Column(JSON)  # List of language codes, e.g. ["en", "bn"]
    max_marks = Column(Float, default=100.0)
    
    # Relationships
    questions = relationship("Question", back_populates="examination", cascade="all, delete-orphan")
    submissions = relationship("Submission", back_populates="examination", cascade="all, delete-orphan")

class Question(Base):
    __tablename__ = "questions"

    id = Column(Integer, primary_key=True)
    examination_id = Column(Integer, ForeignKey("examinations.id"), nullable=False)
    question_number = Column(Integer, nullable=False)
    text = Column(Text, nullable=False)
    answer_key = Column(Text, nullable=False)
    rubric = Column(JSON)  # Grading criteria
    max_marks = Column(Float, nullable=False)

    examination = relationship("Examination", back_populates="questions")

class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True)
    examination_id = Column(Integer, ForeignKey("examinations.id"), nullable=False)
    student_id = Column(String(50), nullable=False)
    file_path = Column(String(512), nullable=False)
    file_hash = Column(String(64), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Workflow status
    is_published = Column(Integer, default=0) # 0=Draft, 1=Published to student
    final_marks = Column(Float)
    teacher_notes = Column(Text)

    examination = relationship("Examination", back_populates="submissions")
    runs = relationship("GradingRun", back_populates="submission", cascade="all, delete-orphan")

class GradingRun(Base):
    __tablename__ = "grading_runs"

    id = Column(Integer, primary_key=True)
    submission_id = Column(Integer, ForeignKey("submissions.id"), nullable=False)
    run_number = Column(Integer, nullable=False)  # 1, 2, or 3
    approach = Column(String(50))  # A (Tesseract), B (IndicDoc), C (VisionAI), D (DirectImage)
    status = Column(SQLEnum(GradingRunStatus), default=GradingRunStatus.PENDING)
    
    # Recognition output
    transcription = Column(Text)
    raw_output = Column(JSON)  # Raw recognition response
    confidence_score = Column(Float)
    processing_time_ms = Column(Integer)
    
    # Grading output
    marks = Column(Float)
    explanation = Column(Text)
    
    # Metadata
    model_version = Column(String(100))
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    submission = relationship("Submission", back_populates="runs")
    revisions = relationship("TeacherRevision", back_populates="run", cascade="all, delete-orphan")

class TeacherRevision(Base):
    """Stores corrections made by teachers to a specific grading run."""
    __tablename__ = "teacher_revisions"

    id = Column(Integer, primary_key=True)
    grading_run_id = Column(Integer, ForeignKey("grading_runs.id"), nullable=False)
    teacher_id = Column(String(50), nullable=False)
    
    # Revisions
    revised_transcription = Column(Text)
    revised_marks = Column(Float)
    correction_notes = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)

    run = relationship("GradingRun", back_populates="revisions")


class User(Base):
    """Application user (teacher, student or admin) with hashed credentials."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(100), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    salt = Column(String(64), nullable=False)
    role = Column(String(20), nullable=False, default="student")  # teacher|student|admin
    student_id = Column(String(50), index=True)  # links to Submission.student_id for students
    display_name = Column(String(150))
    is_active = Column(Integer, default=1)
    created_at = Column(DateTime, default=datetime.utcnow)


class AuthSession(Base):
    """Server-side session token store (opaque bearer tokens, hashed at rest)."""
    __tablename__ = "auth_sessions"

    id = Column(Integer, primary_key=True)
    token_hash = Column(String(64), unique=True, nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Integer, default=0)

    user = relationship("User")
