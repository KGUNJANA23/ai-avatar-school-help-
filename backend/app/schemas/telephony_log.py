from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class TelephonyLogCreate(SchemaBase):
    caller_number: str = Field(min_length=1, max_length=32)
    session_id: UUID
    call_duration: int = Field(ge=0)
    call_status: str = Field(min_length=1, max_length=32)
    timestamp: datetime | None = None


class TelephonyLogUpdate(SchemaBase):
    caller_number: str | None = Field(default=None, max_length=32)
    session_id: UUID | None = None
    call_duration: int | None = Field(default=None, ge=0)
    call_status: str | None = Field(default=None, max_length=32)
    timestamp: datetime | None = None


class TelephonyLogResponse(SchemaBase):
    id: UUID
    caller_number: str
    session_id: UUID
    call_duration: int
    call_status: str
    timestamp: datetime
