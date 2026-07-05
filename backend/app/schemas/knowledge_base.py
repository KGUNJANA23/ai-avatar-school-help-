from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class KnowledgeBaseCreate(SchemaBase):
    category: str = Field(min_length=1, max_length=120)
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    keywords: list[str] = Field(default_factory=list)
    uploaded_by: UUID | None = None


class KnowledgeBaseUpdate(SchemaBase):
    category: str | None = Field(default=None, max_length=120)
    title: str | None = Field(default=None, max_length=255)
    content: str | None = None
    keywords: list[str] | None = None
    uploaded_by: UUID | None = None


class KnowledgeBaseResponse(SchemaBase):
    id: UUID
    category: str
    title: str
    content: str
    keywords: list[str]
    uploaded_by: UUID | None
    created_at: datetime
    updated_at: datetime
