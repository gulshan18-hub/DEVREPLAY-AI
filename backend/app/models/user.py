from datetime import UTC, datetime
from typing import TYPE_CHECKING
from uuid import uuid4

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base

if TYPE_CHECKING:
    from app.models.knowledge import KnowledgeEntry
    from app.models.project import Project
    from app.models.session import DebugSession


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC).replace(tzinfo=None))

    projects: Mapped[list["Project"]] = relationship(back_populates="owner")
    sessions: Mapped[list["DebugSession"]] = relationship(back_populates="owner")
    knowledge_entries: Mapped[list["KnowledgeEntry"]] = relationship(back_populates="author")
