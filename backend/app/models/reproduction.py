from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

if TYPE_CHECKING:
    from app.models.session import DebugSession


class ReproductionJob(Base):
    __tablename__ = "reproduction_jobs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    owner_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("debug_sessions.id"), index=True)
    status: Mapped[str] = mapped_column(String(40), default="awaiting_approval")
    reproduction_steps: Mapped[str] = mapped_column(Text)
    test_command: Mapped[str | None] = mapped_column(Text, nullable=True)
    environment_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    investigation_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )

    session: Mapped["DebugSession"] = relationship()
