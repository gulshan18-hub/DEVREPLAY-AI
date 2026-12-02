from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.knowledge import KnowledgeEntry
from app.models.user import User
from app.schemas.knowledge import KnowledgeCreate, KnowledgeResponse
from app.services.intelligence import redact_secrets

router = APIRouter(prefix="/knowledge", tags=["Knowledge Base"])


def serialize(item: KnowledgeEntry) -> KnowledgeResponse:
    return KnowledgeResponse(
        id=item.id, title=item.title, category=item.category,
        original_error=item.original_error, root_cause=item.root_cause,
        solution=item.solution, tags=item.tags.split(",") if item.tags else [],
        verified=item.verified, created_at=item.created_at,
    )


@router.get("", response_model=list[KnowledgeResponse])
def list_entries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entries = db.scalars(
        select(KnowledgeEntry)
        .where(KnowledgeEntry.author_id == current_user.id)
        .order_by(KnowledgeEntry.created_at.desc())
    ).all()
    return [serialize(item) for item in entries]


@router.post("", response_model=KnowledgeResponse, status_code=201)
def create_entry(
    payload: KnowledgeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entry = KnowledgeEntry(
        author_id=current_user.id, title=payload.title, category=payload.category,
        original_error=redact_secrets(payload.original_error),
        root_cause=redact_secrets(payload.root_cause),
        solution=redact_secrets(payload.solution), tags=",".join(payload.tags), verified=payload.verified,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return serialize(entry)


@router.get("/search", response_model=list[KnowledgeResponse])
def search_entries(
    q: str = Query(min_length=1),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    pattern = f"%{q.lower()}%"
    entries = db.scalars(
        select(KnowledgeEntry).where(
            (KnowledgeEntry.author_id == current_user.id)
            & (
                KnowledgeEntry.title.ilike(pattern)
                | KnowledgeEntry.original_error.ilike(pattern)
                | KnowledgeEntry.solution.ilike(pattern)
            )
        ).order_by(KnowledgeEntry.verified.desc(), KnowledgeEntry.created_at.desc())
    ).all()
    return [serialize(item) for item in entries]
