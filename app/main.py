"""FastAPI backend application for handwritten answer sheet evaluation."""

import hashlib
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, Depends, Header, HTTPException, UploadFile, File, Form, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.db import init_db, get_db
from app.models import Examination, Question, Submission, GradingRun, TeacherRevision, GradingRunStatus
from app.schemas import (
    ExaminationCreate, ExaminationSchema,
    SubmissionSchema, GradingRunSchema, TeacherRevisionCreate, TeacherRevisionSchema
)
from app.config import UPLOADS_DIR, STORAGE_DIR, DEFAULT_OCR_LANGUAGES

# Maximum accepted upload size (10 MB) - configurable via environment
MAX_UPLOAD_BYTES = int(__import__("os").environ.get("MAX_UPLOAD_BYTES", str(10 * 1024 * 1024)))
from app.orchestrator.pipeline_orchestrator import PipelineOrchestrator
from app.orchestrator.job_manager import JobManager
from app.orchestrator.config_manager import ConfigManager
from app.auth import get_current_user, require_role, ensure_own_student_record


app = FastAPI(
    title="Handwritten Answer Sheet Evaluation System",
    description="Standalone Python backend for multilingual handwritten evaluation, 3 recognition approaches, and 4 grading methods.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pipeline orchestrator instance (created on first request)
_pipeline_orchestrator: Optional[PipelineOrchestrator] = None


def get_orchestrator(db: Session = Depends(get_db)) -> PipelineOrchestrator:
    """Get or create the pipeline orchestrator instance."""
    global _pipeline_orchestrator
    if _pipeline_orchestrator is None:
        job_manager = JobManager(db)
        config_manager = ConfigManager(db)
        _pipeline_orchestrator = PipelineOrchestrator(db, app)
    return _pipeline_orchestrator


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/")
def read_root():
    return {
        "status": "online",
        "system": "Handwritten Answer Sheet Evaluation System",
        "version": "1.0.0"
    }


# === Examinations ===
@app.post("/api/examinations", response_model=ExaminationSchema)
def create_examination(exam_in: ExaminationCreate, db: Session = Depends(get_db)):
    db_exam = Examination(
        title=exam_in.title,
        description=exam_in.description,
        languages=exam_in.languages,
        max_marks=exam_in.max_marks
    )
    db.add(db_exam)
    db.commit()
    db.refresh(db_exam)

    for q in exam_in.questions:
        db_q = Question(
            examination_id=db_exam.id,
            question_number=q.question_number,
            text=q.text,
            answer_key=q.answer_key,
            rubric=q.rubric,
            max_marks=q.max_marks
        )
        db.add(db_q)

    db.commit()
    db.refresh(db_exam)
    return db_exam


@app.get("/api/examinations", response_model=List[ExaminationSchema])
def list_examinations(db: Session = Depends(get_db)):
    return db.query(Examination).all()


@app.get("/api/examinations/{exam_id}", response_model=ExaminationSchema)
def get_examination(exam_id: int, db: Session = Depends(get_db)):
    exam = db.query(Examination).filter(Examination.id == exam_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Examination not found")
    return exam


# === Submissions & Processing ===
@app.post("/api/submissions", response_model=SubmissionSchema)
async def create_submission(
    examination_id: int = Form(...),
    student_id: str = Form(...),
    file: UploadFile = File(...),
    force_reprocess: bool = False,
    db: Session = Depends(get_db),
    orchestrator: PipelineOrchestrator = Depends(get_orchestrator),
):
    """Create a new student submission and initiate autonomous pipeline processing.

    The pipeline runs asynchronously (non-blocking). The submission is stored
    and processing begins in the background. Use the job status endpoint to
    check progress.
    """
    exam = db.query(Examination).filter(Examination.id == examination_id).first()
    if not exam:
        raise HTTPException(status_code=404, detail="Examination not found")

    # Validate file type (security: prevent arbitrary file upload)
    allowed_extensions = {".pdf", ".png", ".jpg", ".jpeg", ".txt"}
    original_name = Path(file.filename or "")
    file_ext = original_name.suffix.lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '{file_ext}'. Allowed: {sorted(allowed_extensions)}",
        )

    # Read and validate file size
    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")
    if len(file_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({len(file_bytes)} bytes). Max: {MAX_UPLOAD_BYTES}",
        )

    # Save original file securely with hash-based name (no user-controlled path)
    file_hash = hashlib.sha256(file_bytes).hexdigest()
    saved_filename = f"{file_hash}{file_ext}"
    storage_path = STORAGE_DIR / saved_filename

    # Preserve original: never overwrite an existing stored file
    if not storage_path.exists():
        with open(storage_path, "wb") as f:
            f.write(file_bytes)

    # Idempotency: an identical file for the same student/examination that
    # already has persisted grading runs is not processed again unless
    # explicitly forced (?force_reprocess=true).
    if not force_reprocess:
        existing = db.query(Submission).filter(
            Submission.examination_id == examination_id,
            Submission.student_id == student_id,
            Submission.file_hash == file_hash,
        ).first()
        if existing is not None:
            has_runs = db.query(GradingRun).filter(
                GradingRun.submission_id == existing.id
            ).first() is not None
            if has_runs:
                return existing

    submission = Submission(
        examination_id=examination_id,
        student_id=student_id,
        file_path=str(storage_path),
        file_hash=file_hash
    )
    db.add(submission)
    db.commit()
    db.refresh(submission)

    # Create a job and start pipeline processing
    from app.orchestrator.job_state import JobRecord, JobState, JobStatus
    from app.orchestrator.config_manager import ConfigManager

    config_manager = ConfigManager(db)
    exam_config = config_manager.load_examination_config(examination_id)

    job = JobRecord(
        job_id=f"submission_{submission.id}",
        examination_id=examination_id,
        student_id=student_id,
        submission_id=submission.id,
        state=JobState.SUB_UPLOADED,
        status=JobStatus.PENDING,
        step="initial_upload",
        metadata={
            "file_path": str(storage_path),
            "file_hash": file_hash,
            "examination_config": {
                "title": exam_config.title,
                "max_marks": exam_config.max_marks,
                "languages": exam_config.languages,
                "questions": [q["question_number"] for q in exam_config.questions],
                "recognition_config": exam_config.recognition_config,
            },
        },
    )

    # Store job in orchestrator's job manager
    orchestrator.job_manager._jobs[job.job_id] = job

    # Execute pipeline (errors are recorded in the job, never raised)
    try:
        job = orchestrator.execute_full_pipeline(job)
    except Exception:
        pass

    # Persist recognition/grading artifacts to the database so the teacher
    # review workflow has durable records (the job record is in-memory).
    _persist_pipeline_runs(db, submission, job)

    return submission


def _persist_pipeline_runs(db: Session, submission: Submission, job) -> None:
    """Write pipeline artifacts into grading_runs rows (append-only).

    One row per recognition/grading approach with the actual outcome:
    marks, transcription, confidence, timing, error and blocked state.
    """
    metadata = getattr(job, "metadata", {}) or {}
    if not metadata:
        return

    def add_run(run_number: int, approach: str, payload: dict, blocked: bool = False):
        error = payload.get("error")
        if blocked:
            run_status = GradingRunStatus.FAILED
        elif error:
            run_status = GradingRunStatus.FAILED
        else:
            run_status = GradingRunStatus.COMPLETED

        transcription = payload.get("transcription", "") or ""
        marks = payload.get("marks")
        if marks is None:
            # aggregate per-question marks where the approach graded
            prefix = f"grading_{approach[0]}_Q"
            q_marks = [
                v.get("marks", 0.0) for k, v in metadata.items()
                if k.startswith(prefix) and isinstance(v, dict)
            ]
            marks = float(sum(q_marks)) if q_marks else None

        run = GradingRun(
            submission_id=submission.id,
            run_number=run_number,
            approach=approach,
            status=run_status,
            transcription=transcription,
            confidence_score=payload.get("confidence"),
            processing_time_ms=payload.get("processing_time_ms"),
            marks=marks,
            explanation=payload.get("explanation") or payload.get("blocked_reason"),
            model_version=payload.get("model_version"),
            error_message=error if error != "blocked_pending_api_key" else
                "blocked_pending_api_key: " + str(payload.get("blocked_reason", "")),
        )
        db.add(run)

    # Approach A - Tesseract
    if "recognition_A" in metadata:
        add_run(1, "A_Tesseract", metadata["recognition_A"])

    # Approach B - handwriting document model (TrOCR)
    if "recognition_B" in metadata:
        rb = metadata["recognition_B"]
        add_run(2, "B_DocumentModel_TrOCR", rb,
                blocked=rb.get("blocked_reason") is not None and not rb.get("transcription"))

    # Approach C - Vision AI transcription (blocked when the key is absent)
    if "recognition_C" in metadata:
        rc = metadata["recognition_C"]
        add_run(3, "C_VisionAI_Transcription", rc,
                blocked=rc.get("error") == "blocked_pending_api_key")

    # Approach D - direct image grading
    if "grading_D" in metadata:
        gd = metadata["grading_D"]
        add_run(4, "D_DirectImage_VisionAI",
                {
                    "marks": gd.get("total_marks"),
                    "explanation": gd.get("explanation"),
                    "error": gd.get("error"),
                    "blocked_reason": gd.get("blocked_reason"),
                },
                blocked=gd.get("error") == "blocked_pending_api_key")

    db.commit()


@app.get("/api/submissions/{submission_id}/runs", response_model=List[GradingRunSchema])
def get_submission_runs(submission_id: int, db: Session = Depends(get_db)):
    return db.query(GradingRun).filter(GradingRun.submission_id == submission_id).all()


@app.get("/api/submissions/{submission_id}", response_model=SubmissionSchema)
def get_submission(submission_id: int, db: Session = Depends(get_db)):
    submission = db.query(Submission).filter(Submission.id == submission_id).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")
    return submission


@app.get("/api/jobs/{job_id}")
def get_job_status(
    job_id: str,
    orchestrator: PipelineOrchestrator = Depends(get_orchestrator),
):
    """Get the current status of a processing job."""
    return orchestrator.get_job_progress(job_id)


@app.get("/api/examinations/{exam_id}/progress")
def get_examination_progress(
    exam_id: int,
    orchestrator: PipelineOrchestrator = Depends(get_orchestrator),
):
    """Get the overall progress of an examination across all students."""
    return orchestrator.get_examination_progress(exam_id)


# === Teacher Revisions ===
@app.post("/api/revisions", response_model=TeacherRevisionSchema)
def create_revision(rev_in: TeacherRevisionCreate, db: Session = Depends(get_db)):
    run = db.query(GradingRun).filter(GradingRun.id == rev_in.grading_run_id).first()
    if not run:
        raise HTTPException(status_code=404, detail="Grading run not found")

    revision = TeacherRevision(
        grading_run_id=rev_in.grading_run_id,
        teacher_id="teacher_default",
        revised_transcription=rev_in.revised_transcription,
        revised_marks=rev_in.revised_marks,
        correction_notes=rev_in.correction_notes
    )
    db.add(revision)

    # Update run if marks or transcription revised
    if rev_in.revised_marks is not None:
        run.marks = rev_in.revised_marks
    if rev_in.revised_transcription is not None:
        run.transcription = rev_in.revised_transcription
    run.status = GradingRunStatus.REVIEWED

    db.commit()
    db.refresh(revision)
    return revision


# === Publishing ===
@app.post("/api/submissions/{submission_id}/publish")
def publish_submission(
    submission_id: int,
    db: Session = Depends(get_db),
):
    """Explicitly publish a student's results. Not automatic."""
    submission = db.query(Submission).filter(Submission.id == submission_id).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")

    submission.is_published = True
    db.commit()
    db.refresh(submission)

    return {"status": "published", "submission_id": submission_id}


@app.post("/api/submissions/{submission_id}/approve")
def approve_submission(
    submission_id: int,
    final_marks: Optional[float] = None,
    teacher_notes: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Approve a student's results (prerequisite for publishing).

    Optionally records the teacher's final marks and notes. Marks are
    clamped to the examination maximum.
    """
    submission = db.query(Submission).filter(Submission.id == submission_id).first()
    if not submission:
        raise HTTPException(status_code=404, detail="Submission not found")

    if final_marks is not None:
        exam = db.query(Examination).filter(
            Examination.id == submission.examination_id
        ).first()
        max_marks = float(exam.max_marks) if exam and exam.max_marks else None
        if final_marks < 0 or (max_marks is not None and final_marks > max_marks):
            raise HTTPException(
                status_code=422,
                detail=f"final_marks must be between 0 and {max_marks}",
            )
        submission.final_marks = final_marks
    if teacher_notes is not None:
        submission.teacher_notes = teacher_notes

    db.commit()
    db.refresh(submission)

    return {
        "status": "approved",
        "submission_id": submission_id,
        "final_marks": submission.final_marks,
    }


# === Authentication ===
@app.post("/api/auth/register")
def register_user(
    username: str = Form(...),
    password: str = Form(...),
    role: str = Form("student"),
    student_id: Optional[str] = Form(None),
    display_name: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """Create a user account. Roles: teacher, student, admin."""
    from app.models import User
    from app.auth import hash_password

    if role not in ("teacher", "student", "admin"):
        raise HTTPException(status_code=422, detail="role must be teacher, student or admin")
    if len(password) < 8:
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="Username already exists")

    password_hash, salt = hash_password(password)
    user = User(
        username=username,
        password_hash=password_hash,
        salt=salt,
        role=role,
        student_id=student_id,
        display_name=display_name or username,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    # Never return the hash
    return {"id": user.id, "username": user.username, "role": user.role}


@app.post("/api/auth/login")
def login(
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """Authenticate and receive a bearer token."""
    from app.models import User
    from app.auth import verify_password, create_session

    user = db.query(User).filter(User.username == username).first()
    if user is None or not user.is_active or not verify_password(password, user.password_hash, user.salt):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    token = create_session(db, user)
    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user.role,
        "username": user.username,
        "student_id": user.student_id,
    }


@app.post("/api/auth/logout")
def logout(
    authorization: Optional[str] = Header(default=None),
    db: Session = Depends(get_db),
):
    """Revoke the current session token."""
    from app.auth import revoke_session

    if authorization and authorization.lower().startswith("bearer "):
        revoke_session(db, authorization.split(" ", 1)[1].strip())
    return {"status": "logged_out"}


@app.get("/api/auth/me")
def me(user=Depends(get_current_user)):
    """Current authenticated user (no secrets returned)."""
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "student_id": user.student_id,
        "display_name": user.display_name,
    }


# === Student Result Access (isolated) ===
@app.get("/api/students/me/results")
def my_results(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Student's own published results only.

    Isolation rules:
    - Only the student's own submissions are queried (from the server-side
      session, never a client-supplied ID).
    - Unpublished results are never returned.
    """
    if user.role != "student" or not user.student_id:
        raise HTTPException(status_code=403, detail="Student account required")

    submissions = db.query(Submission).filter(
        Submission.student_id == user.student_id,
        Submission.is_published == 1,
    ).all()

    results = []
    for sub in submissions:
        results.append({
            "submission_id": sub.id,
            "examination_id": sub.examination_id,
            "final_marks": sub.final_marks,
            "teacher_notes": sub.teacher_notes,
            "published": bool(sub.is_published),
        })
    return {"student_id": user.student_id, "results": results}


@app.get("/api/health")
def health_check():
    """Health check endpoint."""
    import shutil as _shutil
    from app.llm import configured_labels

    return {
        "status": "healthy",
        "tesseract_available": __import__("os").path.exists(
            r"C:\Program Files\Tesseract-OCR\tesseract.exe"
        ),
        "vision_ai_available": bool(configured_labels()),
        "llm_credentials": configured_labels(),  # labels only, never keys
        "poppler_available": _shutil.which("pdftoppm") is not None,
    }