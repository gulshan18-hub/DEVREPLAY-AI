# API reference

FastAPI publishes interactive OpenAPI documentation at `/docs`.

All routes below require a bearer access token unless noted.

## System

- `GET /api/v1/health` — API and database readiness.

## Authentication

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh` — rotates refresh tokens.
- `POST /api/v1/auth/logout` — revokes the access and refresh tokens.
- `POST /api/v1/auth/password-reset/request`
- `POST /api/v1/auth/password-reset/confirm`
- `GET /api/v1/auth/me`
- `GET /api/v1/auth/export`
- `DELETE /api/v1/auth/me` — requires password confirmation.

## Debugging and analysis

- `POST /api/v1/sessions`, `GET /api/v1/sessions`
- `GET`, `PATCH`, and `DELETE /api/v1/sessions/{session_id}`
- `POST /api/v1/sessions/{session_id}/share?organization_id=...`
- `POST /api/v1/analysis/classify`
- `POST /api/v1/analysis/evaluate`
- `POST /api/v1/analysis/root-cause`
- `POST /api/v1/analysis/similar-errors`
- `POST /api/v1/analysis/explain`
- `POST /api/v1/ai/explain` — optional configured OpenAI-compatible provider.

## Supporting workflows

- `POST /api/v1/environment/analyze`
- `POST /api/v1/environment/compare`
- `POST /api/v1/reproduction/create`
- `POST /api/v1/reproduction/{job_id}/approve`
- `GET /api/v1/reproduction/{job_id}`
- `GET /api/v1/reproduction/{job_id}/report`
- `GET /api/v1/knowledge`
- `POST /api/v1/knowledge`
- `GET /api/v1/knowledge/search?q=...`
- `GET`, `POST /api/v1/projects`
- `DELETE /api/v1/projects/{project_id}`
- `GET`, `POST /api/v1/organizations`
- `GET`, `POST /api/v1/organizations/{organization_id}/members`
- `GET /api/v1/analytics/overview`

Reproduction creates and exports instructions; it intentionally does not execute user commands. Similar-error search currently uses TF-IDF cosine over records the caller is allowed to see.
