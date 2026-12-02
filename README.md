# DevReplay AI

DevReplay AI is a developer debugging and software reproducibility platform.

## Implemented

- Professional marketing and product interface
- Registration, login, refresh rotation, logout/revocation, password reset and JWT-protected API routes
- PostgreSQL-ready SQLAlchemy database models with SQLite local fallback
- Database-backed debug session creation and ownership checks
- Secret redaction, rate limiting, rule-based classification and TF-IDF baseline model
- Ranked root-cause hypotheses and knowledge base records
- Real analytics calculated from database records
- React dashboard with sessions, activity and category views
- Docker and Docker Compose configuration
- Typer CLI with login, history, search and consent-based log analysis
- Automated backend health/API tests
- Password reset tokens
- TF-IDF + Logistic Regression classification with evaluation reporting
- Environment manifest parsing for Python and Node.js
- Explicitly approved reproduction packages
- Optional OpenAI-compatible LLM explanation provider
- Organization and team membership database models
- Organization membership and explicit session sharing APIs
- Account export and password-confirmed deletion
- Playwright landing/auth smoke test

The classifier's small built-in examples are a demonstration baseline only; its score is not calibrated and must not be represented as production accuracy. Similar-error retrieval is TF-IDF cosine, not a sentence-transformer embedding model. Reproduction reports are instruction packages only: the app deliberately does not execute user-supplied commands.

## Technology

- React 19, TypeScript, Vite
- FastAPI, Pydantic, SQLAlchemy
- PostgreSQL persistence (pgvector is reserved for a future embedding-search phase)
- Docker Compose

## Development

Requirements: Node.js 24+, Python 3.13+, Docker Desktop.

```powershell
cd frontend
npm install
npm run dev

cd ../backend
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

The frontend runs at `http://localhost:5173`; the API runs at `http://localhost:8000`.

## Production deployment

1. Copy `.env.example` to `.env` and set `APP_ENV=production`, a random `JWT_SECRET_KEY` (32+ characters), strong database credentials, production `COMPOSE_DATABASE_URL`, HTTPS `CORS_ORIGINS`, and SMTP settings.
2. Set `COMPOSE_DATABASE_URL` with the database service hostname (or your managed PostgreSQL URL); `DATABASE_URL` is used for running the backend directly on the host.
3. Run `docker compose up --build -d postgres backend frontend`. Backend startup applies Alembic migrations.
4. Place the frontend and backend behind HTTPS with a reverse proxy or managed hosting.
5. Do not expose the PostgreSQL port publicly.
6. Never commit `.env`, API keys, private logs or credentials.

Password reset is sent through configured SMTP. Without an LLM API key, local classification and ranking remain available. Rate limiting is in-process; multi-instance deployments should place a shared rate-limit store/API gateway in front of the service.
