from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.organization import TeamMembership
from app.models.session import DebugSession
from app.models.user import User
from app.schemas.session import SessionCreate, SessionResponse, SessionUpdate
from app.services.intelligence import classify_error, rank_root_causes, redact_secrets

router = APIRouter(prefix="/sessions", tags=["Debug Sessions"])


def serialize(item: DebugSession) -> SessionResponse:
    return SessionResponse(
        id=item.id, organization_id=item.organization_id, project_name=item.project_name, title=item.title, language=item.language,
        error_text=item.error_text, stack_trace=item.stack_trace, environment=item.environment,
        notes=item.notes, category=item.category, status=item.status,
        verification_status=item.verification_status, root_cause_summary=item.root_cause_summary,
        created_at=item.created_at, resolved_at=item.resolved_at,
    )


def can_view_session(db: Session, item: DebugSession, user: User) -> bool:
    if item.owner_id == user.id:
        return True
    if not item.organization_id:
        return False
    return db.scalar(
        select(TeamMembership.id).where(
            TeamMembership.organization_id == item.organization_id,
            TeamMembership.user_id == user.id,
        )
    ) is not None


@router.post("", response_model=SessionResponse, status_code=201)
def create_session(
    payload: SessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    category, reason = classify_error(payload.error_text, payload.stack_trace)
    candidates = rank_root_causes(category, payload.error_text, payload.stack_trace)
    item = DebugSession(
        owner_id=current_user.id,
        project_name=payload.project_name,
        title=payload.title,
        language=payload.language,
        error_text=redact_secrets(payload.error_text),
        stack_trace=redact_secrets(payload.stack_trace) if payload.stack_trace else None,
        environment=redact_secrets(payload.environment) if payload.environment else None,
        notes=redact_secrets(payload.notes) if payload.notes else None,
        category=category,
        root_cause_summary=f"{reason}. Leading hypothesis: {candidates[0]['title']}.",
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return serialize(item)


@router.get("", response_model=list[SessionResponse])
def list_sessions(
    search: str | None = None,
    status_filter: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership_orgs = select(TeamMembership.organization_id).where(
        TeamMembership.user_id == current_user.id
    )
    statement = select(DebugSession).where(
        (DebugSession.owner_id == current_user.id)
        | (DebugSession.organization_id.in_(membership_orgs))
    )
    if status_filter:
        statement = statement.where(DebugSession.status == status_filter)
    if search:
        pattern = f"%{search.lower()}%"
        statement = statement.where(DebugSession.title.ilike(pattern))
    statement = statement.order_by(DebugSession.created_at.desc())
    return [serialize(item) for item in db.scalars(statement).all()]


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    item = db.get(DebugSession, session_id)
    if not item or not can_view_session(db, item, current_user):
        raise HTTPException(status_code=404, detail="Debug session not found")
    return serialize(item)


@router.post("/{session_id}/share")
def share_session(
    session_id: str,
    organization_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.get(DebugSession, session_id)
    if not item or item.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Debug session not found")
    membership = db.scalar(
        select(TeamMembership.id).where(
            TeamMembership.organization_id == organization_id,
            TeamMembership.user_id == current_user.id,
        )
    )
    if not membership:
        raise HTTPException(status_code=403, detail="You must belong to this organization to share a session")
    item.organization_id = organization_id
    db.commit()
    db.refresh(item)
    return serialize(item)


@router.patch("/{session_id}", response_model=SessionResponse)
def update_session(
    session_id: str,
    payload: SessionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = db.get(DebugSession, session_id)
    if not item or item.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Debug session not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, field, value)
    if payload.status == "resolved":
        item.resolved_at = datetime.now(UTC).replace(tzinfo=None)
    db.commit()
    db.refresh(item)
    return serialize(item)


@router.delete("/{session_id}", status_code=204)
def delete_session(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    item = db.get(DebugSession, session_id)
    if not item or item.owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Debug session not found")
    db.delete(item)
    db.commit()
