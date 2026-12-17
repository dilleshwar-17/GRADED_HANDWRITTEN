# Database Schema

SQLAlchemy declarative models in `app/models.py`. SQLite in development
(`data/database.sqlite`), PostgreSQL-ready (no SQLite-specific types).

## Tables

### `examinations`
| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | |
| title | String(255) | required |
| description | Text | nullable |
| created_at | DateTime | default now |
| languages | JSON | e.g. `["eng"]` |
| max_marks | Float | default 100 |

Relationships: `questions`, `submissions` (cascade delete).

### `questions`
| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | |
| examination_id | Integer FK -> examinations.id | required |
| question_number | Integer | required |
| text | Text | required |
| answer_key | Text | required |
| rubric | JSON | nullable |
| max_marks | Float | required |

### `submissions`
| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | |
| examination_id | Integer FK | required |
| student_id | String(50) | required |
| file_path | String(512) | hash-named original |
| file_hash | String(64) | indexed, SHA-256 |
| created_at | DateTime | |
| is_published | Integer | 0 = draft, 1 = published |
| final_marks | Float | nullable |
| teacher_notes | Text | nullable |

### `grading_runs`
| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | |
| submission_id | Integer FK | required |
| run_number | Integer | 1..N (never overwritten) |
| approach | String(50) | `A_Tesseract`, `C_VisionAI_Transcription`, `D_DirectImage_VisionAI`, ... |
| status | Enum | pending/processing/completed/failed/reviewed/approved |
| transcription | Text | recognition output |
| raw_output | JSON | raw engine response |
| confidence_score | Float | |
| processing_time_ms | Integer | |
| marks | Float | nullable |
| explanation | Text | |
| model_version | String(100) | |
| error_message | Text | |
| created_at / updated_at | DateTime | |

### `teacher_revisions`
| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | |
| grading_run_id | Integer FK | required |
| teacher_id | String(50) | |
| revised_transcription | Text | |
| revised_marks | Float | |
| correction_notes | Text | |
| created_at | DateTime | |

Append-only: earlier revisions are never modified.

### `users`
| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | |
| username | String(100) | unique, indexed |
| password_hash | String(255) | PBKDF2-HMAC-SHA256 |
| salt | String(64) | per-user random salt |
| role | String(20) | teacher / student / admin |
| student_id | String(50) | indexed; links student accounts to submissions |
| display_name | String(150) | |
| is_active | Integer | default 1 |
| created_at | DateTime | |

### `auth_sessions`
| Column | Type | Notes |
|--------|------|-------|
| id | Integer PK | |
| token_hash | String(64) | unique, indexed (SHA-256 of bearer token) |
| user_id | Integer FK -> users.id | |
| created_at | DateTime | |
| expires_at | DateTime | |
| revoked | Integer | 0/1 |

## Migrations

Development uses `Base.metadata.create_all()` via `app.db.init_db()`.
For production, introduce Alembic (the schema avoids SQLite-specific types,
so migration to PostgreSQL only requires changing the connection URL).

## Auditability

Every grading result is traceable to: original document hash, submission,
grading run, model version, teacher revisions and publication flag.
