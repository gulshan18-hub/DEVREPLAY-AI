from datetime import datetime

from pydantic import BaseModel, Field


class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=3, max_length=255)
    category: str = Field(max_length=80)
    original_error: str = Field(min_length=3)
    root_cause: str = Field(min_length=3)
    solution: str = Field(min_length=3)
    tags: list[str] = Field(default_factory=list)
    verified: bool = False


class KnowledgeResponse(BaseModel):
    id: str
    title: str
    category: str
    original_error: str
    root_cause: str
    solution: str
    tags: list[str]
    verified: bool
    created_at: datetime
