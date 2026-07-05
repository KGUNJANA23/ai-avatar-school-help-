from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class SystemLogCreate(SchemaBase):
    log_level: str = Field(min_length=1, max_length=32)
    module: str = Field(min_length=1, max_length=120)
    message: str = Field(min_length=1)
    created_at: datetime | None = None


class SystemLogUpdate(SchemaBase):
    log_level: str | None = Field(default=None, max_length=32)
    module: str | None = Field(default=None, max_length=120)
    message: str | None = None
    created_at: datetime | None = None


class SystemLogResponse(SchemaBase):
    id: UUID
    log_level: str
    module: str
    message: str
    created_at: datetime
