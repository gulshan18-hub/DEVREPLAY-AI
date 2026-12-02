from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.organization import TeamMembership
from app.models.session import DebugSession
from app.models.user import User
from app.services.intelligence import classify_error, rank_root_causes, redact_secrets
from app.services.ml_pipeline import classifier

router = APIRouter(prefix="/analysis", tags=["AI Analysis"])


class ErrorInput(BaseModel):
    error_text: str = Field(min_length=3, max_length=100_000)
    stack_trace: str | None = Field(default=None, max_length=500_000)


@router.post("/classify")
def classify(payload: ErrorInput, _: User = Depends(get_current_user)):
    result = classifier.classify(payload.error_text, payload.stack_trace)
    return {
        "category": result.category,
        "score": round(result.score, 3) if result.score is not None else None,
        "score_interpretation": "Uncalibrated model score, not a probability." if result.score is not None else None,
        "evidence": result.evidence,
        "method": result.method,
    }


@router.post("/evaluate")
def evaluate(_: User = Depends(get_current_user)):
    return classifier.evaluate()


@router.post("/root-cause")
def root_cause(payload: ErrorInput, _: User = Depends(get_current_user)):
    category, _ = classify_error(payload.error_text, payload.stack_trace)
    return {
        "category": category,
        "confidence_interpretation": "Heuristic ranking score, not a calibrated probability.",
        "candidates": rank_root_causes(category, payload.error_text, payload.stack_trace),
    }


@router.post("/similar-errors")
def similar_errors(
    payload: ErrorInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    membership_orgs = select(TeamMembership.organization_id).where(
        TeamMembership.user_id == current_user.id
    )
    matches = db.scalars(
        select(DebugSession)
        .where(
            (DebugSession.owner_id == current_user.id)
            | (DebugSession.organization_id.in_(membership_orgs))
        )
        .order_by(DebugSession.created_at.desc())
        .limit(500)
    ).all()
    ranked = classifier.retrieve_similar(
        f"{payload.error_text}\n{payload.stack_trace or ''}",
        [
            {
                "id": item.id,
                "title": item.title,
                "error_text": f"{item.error_text}\n{item.stack_trace or ''}",
                "category": item.category,
                "status": item.status,
                "verification_status": item.verification_status,
            }
            for item in matches
        ],
    )
    return {
        "matches": ranked,
        "method": "TF-IDF cosine similarity over accessible session history; not embedding search.",
    }


@router.post("/explain")
def explain(payload: ErrorInput, _: User = Depends(get_current_user)):
    safe_text = redact_secrets(payload.error_text)
    category, evidence = classify_error(safe_text, payload.stack_trace)
    candidates = rank_root_causes(category, safe_text, payload.stack_trace)
    return {
        "summary": f"The redacted error is most consistent with {category.lower()}.",
        "observed": evidence,
        "hypothesis": candidates[0]["title"] if candidates else "Further evidence is required",
        "feature_contributions": classifier.explain_features(
            f"{safe_text}\n{payload.stack_trace or ''}"
        ),
        "next_steps": [
            "Capture the exact runtime and dependency versions.",
            "Reproduce the failure with the smallest relevant input.",
            "Inspect the first application frame in the stack trace.",
        ],
        "llm_enabled": False,
    }
