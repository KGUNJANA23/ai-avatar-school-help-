from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class FeedbackCreate(SchemaBase):
    user_id: UUID
    session_id: UUID
    rating: int = Field(ge=1, le=5)
    comment: str | None = None


class FeedbackUpdate(SchemaBase):
    rating: int | None = Field(default=None, ge=1, le=5)
    comment: str | None = None


class FeedbackResponse(SchemaBase):
    id: UUID
    user_id: UUID
    session_id: UUID
    rating: int
    comment: str | None
    created_at: datetime
    updated_at: datetime
