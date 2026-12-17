# API Documentation

Auto-generated from the live FastAPI OpenAPI schema.
Base URL (development): `http://127.0.0.1:8000`
Interactive docs: `/docs` (Swagger UI) and `/redoc`

## Endpoints

| Method | Path | Summary |
|--------|------|---------|
| GET | `/` | Read Root |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/logout` | Logout |
| GET | `/api/auth/me` | Me |
| POST | `/api/auth/register` | Register User |
| GET | `/api/examinations` | List Examinations |
| POST | `/api/examinations` | Create Examination |
| GET | `/api/examinations/{exam_id}` | Get Examination |
| GET | `/api/examinations/{exam_id}/progress` | Get Examination Progress |
| GET | `/api/health` | Health Check |
| GET | `/api/jobs/{job_id}` | Get Job Status |
| POST | `/api/revisions` | Create Revision |
| GET | `/api/students/me/results` | My Results |
| POST | `/api/submissions` | Create Submission |
| GET | `/api/submissions/{submission_id}` | Get Submission |
| POST | `/api/submissions/{submission_id}/approve` | Approve Submission |
| POST | `/api/submissions/{submission_id}/publish` | Publish Submission |
| GET | `/api/submissions/{submission_id}/runs` | Get Submission Runs |

## Authentication

Protected endpoints use bearer tokens:

1. `POST /api/auth/register` with form fields `username`, `password`, `role`.
2. `POST /api/auth/login` returns `access_token`.
3. Send `Authorization: Bearer <token>` on subsequent requests.

## Data Safety Rules

- Student results are only returned when published (`is_published = 1`).
- A student token can only access that student's own records.
- AI marks are never published automatically; publication is an
  explicit teacher action (`POST /api/submissions/{id}/publish`).
