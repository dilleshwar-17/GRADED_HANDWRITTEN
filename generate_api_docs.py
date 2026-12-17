#!/usr/bin/env python
"""Generate docs/api-documentation.md from the live FastAPI OpenAPI schema."""

import os

from app.main import app

schema = app.openapi()

lines = [
    "# API Documentation",
    "",
    "Auto-generated from the live FastAPI OpenAPI schema.",
    "Base URL (development): `http://127.0.0.1:8000`",
    "Interactive docs: `/docs` (Swagger UI) and `/redoc`",
    "",
    "## Endpoints",
    "",
    "| Method | Path | Summary |",
    "|--------|------|---------|",
]

for path, methods in sorted(schema.get("paths", {}).items()):
    for method, op in methods.items():
        summary = op.get("summary") or op.get("description", "").split("\n")[0]
        lines.append(f"| {method.upper()} | `{path}` | {summary} |")

lines += [
    "",
    "## Authentication",
    "",
    "Protected endpoints use bearer tokens:",
    "",
    "1. `POST /api/auth/register` with form fields `username`, `password`, `role`.",
    "2. `POST /api/auth/login` returns `access_token`.",
    "3. Send `Authorization: Bearer <token>` on subsequent requests.",
    "",
    "## Data Safety Rules",
    "",
    "- Student results are only returned when published (`is_published = 1`).",
    "- A student token can only access that student's own records.",
    "- AI marks are never published automatically; publication is an",
    "  explicit teacher action (`POST /api/submissions/{id}/publish`).",
]

os.makedirs("docs", exist_ok=True)
with open(os.path.join("docs", "api-documentation.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print(f"Wrote docs/api-documentation.md with {len(schema.get('paths', {}))} paths")
