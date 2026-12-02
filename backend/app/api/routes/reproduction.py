from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.reproduction import ReproductionJob
from app.models.session import DebugSession
from app.models.user import User
from app.services.intelligence import redact_secrets

router = APIRouter(prefix="/reproduction", tags=["Reproduction"])


class ReproductionCreate(BaseModel):
    session_id: str
    reproduction_steps: str = Field(min_length=3, max_length=50_000)
    test_command: str | None = Field(default=None, max_length=5_000)
    environment_metadata: dict[str, str] = Field(default_factory=dict)
    investigation_notes: str | None = Field(default=None, max_length=50_000)


def serialize(job: ReproductionJob) -> dict:
    return {
        "id": job.id,
        "session_id": job.session_id,
        "status": job.status,
        "execution_allowed": False,
        "reproduction_steps": job.reproduction_steps,
        "test_command": job.test_command,
        "environment_metadata": job.environment_metadata,
        "investigation_notes": job.investigation_notes,
        "created_at": job.created_at.isoformat(),
        "updated_at": job.updated_at.isoformat(),
    }


@router.post("/create", status_code=201)
def create_job(
    payload: ReproductionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    session = db.get(DebugSession, payload.session_id)
    if not session or session.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Debug session not found")

    job = ReproductionJob(
        owner_id=current_user.id,
        session_id=session.id,
        reproduction_steps=redact_secrets(payload.reproduction_steps),
        test_command=redact_secrets(payload.test_command) if payload.test_command else None,
        environment_metadata={
            key: redact_secrets(value) for key, value in payload.environment_metadata.items()
        },
        investigation_notes=(
            redact_secrets(payload.investigation_notes) if payload.investigation_notes else None
        ),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return serialize(job)


@router.post("/{job_id}/approve")
def approve_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    job = db.scalar(
        select(ReproductionJob).where(
            ReproductionJob.id == job_id,
            ReproductionJob.owner_id == current_user.id,
        )
    )
    if not job:
        raise HTTPException(status_code=404, detail="Reproduction job not found")
    job.status = "instructions_ready"
    job.updated_at = datetime.now(UTC)
    db.commit()
    db.refresh(job)
    return {
        **serialize(job),
        "execution_output": (
            "Execution was not performed. Reproduction instructions are ready. "
            "Run commands only in an isolated environment with explicit approval."
        ),
    }


@router.get("/{job_id}")
def get_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    job = db.scalar(
        select(ReproductionJob).where(
            ReproductionJob.id == job_id,
            ReproductionJob.owner_id == current_user.id,
        )
    )
    if not job:
        raise HTTPException(status_code=404, detail="Reproduction job not found")
    return serialize(job)


@router.get("/{job_id}/report", response_class=PlainTextResponse)
def download_report(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> PlainTextResponse:
    job = db.scalar(
        select(ReproductionJob).where(
            ReproductionJob.id == job_id,
            ReproductionJob.owner_id == current_user.id,
        )
    )
    if not job:
        raise HTTPException(status_code=404, detail="Reproduction job not found")
    session = db.get(DebugSession, job.session_id)
    if not session or session.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Debug session not found")

    environment = "\n".join(f"- {key}: {value}" for key, value in job.environment_metadata.items())
    report = f"""# DevReplay debugging report

## Investigation
- Title: {session.title}
- Project: {session.project_name}
- Language: {session.language}
- Category: {session.category}
- Status: {session.status}
- Created: {session.created_at.isoformat()}

## Error
{session.error_text}

## Stack trace
{session.stack_trace or "Not provided"}

## Environment metadata
{environment or "Not provided"}

## Reproduction steps
{job.reproduction_steps}

## Suggested test command
{job.test_command or "Not provided"}

## Notes
{job.investigation_notes or session.notes or "None"}

## Safety
This report contains instructions only. DevReplay did not execute the command.
"""
    return PlainTextResponse(
        report,
        headers={"Content-Disposition": f'attachment; filename="devreplay-{job.id}.md"'},
    )
