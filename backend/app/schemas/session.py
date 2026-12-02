from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SessionCreate(BaseModel):
    project_name: str = Field(min_length=1, max_length=160)
    title: str = Field(min_length=3, max_length=255)
    language: str = Field(max_length=40)
    error_text: str = Field(min_length=3, max_length=100_000)
    stack_trace: str | None = Field(default=None, max_length=500_000)
    environment: str | None = Field(default=None, max_length=50_000)
    notes: str | None = Field(default=None, max_length=50_000)


class SessionUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=255)
    status: Literal["open", "resolved", "closed"] | None = None
    notes: str | None = Field(default=None, max_length=50_000)
    root_cause_summary: str | None = None


class SessionResponse(BaseModel):
    id: str
    organization_id: str | None = None
    project_name: str
    title: str
    language: str
    error_text: str
    stack_trace: str | None
    environment: str | None
    notes: str | None
    category: str
    status: str
    verification_status: str
    root_cause_summary: str | None
    created_at: datetime
    resolved_at: datetime | None
