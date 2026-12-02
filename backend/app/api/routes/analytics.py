from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user
from app.database.session import get_db
from app.models.session import DebugSession
from app.models.user import User

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview")
def overview(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    base = select(DebugSession).where(DebugSession.owner_id == current_user.id)
    sessions = db.scalars(base).all()
    total = len(sessions)
    open_count = sum(item.status == "open" for item in sessions)
    resolved = sum(item.status == "resolved" for item in sessions)
    verified = sum(item.verification_status == "verified" for item in sessions)

    category_counts = {}
    for item in sessions:
        category_counts[item.category] = category_counts.get(item.category, 0) + 1

    durations = [
        (item.resolved_at - item.created_at).total_seconds() / 3600
        for item in sessions
        if item.resolved_at and item.resolved_at >= item.created_at
    ]
    average_resolution_hours = round(sum(durations) / len(durations), 1) if durations else None

    today = datetime.now(UTC)
    weekly_activity = []
    for offset in range(6, -1, -1):
        day = (today - timedelta(days=offset)).date()
        count = sum(item.created_at.date() == day for item in sessions)
        weekly_activity.append({"date": day.isoformat(), "sessions": count})

    return {
        "total_sessions": total,
        "open_investigations": open_count,
        "resolved_investigations": resolved,
        "verified_fixes": verified,
        "verified_fix_rate": round(verified / total, 3) if total else 0,
        "average_resolution_hours": average_resolution_hours,
        "category_distribution": [
            {"category": category, "count": count}
            for category, count in sorted(category_counts.items(), key=lambda entry: (-entry[1], entry[0]))
        ],
        "weekly_activity": weekly_activity,
    }
