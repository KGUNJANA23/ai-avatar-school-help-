from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class AvatarLogCreate(SchemaBase):
    session_id: UUID
    avatar_state: str = Field(min_length=1, max_length=120)
    generated_voice: str | None = Field(default=None, max_length=255)
    response_latency: float | None = Field(default=None, ge=0)
    timestamp: datetime | None = None


class AvatarLogUpdate(SchemaBase):
    avatar_state: str | None = Field(default=None, max_length=120)
    generated_voice: str | None = Field(default=None, max_length=255)
    response_latency: float | None = Field(default=None, ge=0)
    timestamp: datetime | None = None


class AvatarLogResponse(SchemaBase):
    id: UUID
    session_id: UUID
    avatar_state: str
    generated_voice: str | None
    response_latency: float | None
    timestamp: datetime
