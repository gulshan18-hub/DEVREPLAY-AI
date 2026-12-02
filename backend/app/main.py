from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy.exc import SQLAlchemyError

from app.api.routes import (
    analysis,
    analytics,
    auth,
    environment,
    knowledge,
    llm,
    organizations,
    projects,
    reproduction,
    sessions,
)
from app.core.config import settings
from app.core.rate_limit import limiter
from app.database.session import engine

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="AI-powered developer debugging and reproducibility platform",
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_, exc):
    return JSONResponse(
        status_code=422,
        content={"detail": "Validation failed", "errors": exc.errors()},
    )


app.include_router(auth.router, prefix="/api/v1")
app.include_router(sessions.router, prefix="/api/v1")
app.include_router(analysis.router, prefix="/api/v1")
app.include_router(knowledge.router, prefix="/api/v1")
app.include_router(analytics.router, prefix="/api/v1")
app.include_router(environment.router, prefix="/api/v1")
app.include_router(reproduction.router, prefix="/api/v1")
app.include_router(llm.router, prefix="/api/v1")
app.include_router(projects.router, prefix="/api/v1")
app.include_router(organizations.router, prefix="/api/v1")

@app.get("/api/v1/health", tags=["System"])
def health() -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.exec_driver_sql("SELECT 1")
    except SQLAlchemyError as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "ok", "service": settings.app_name}
