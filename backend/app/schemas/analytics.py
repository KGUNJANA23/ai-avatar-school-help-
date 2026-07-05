from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.schemas.common import SchemaBase


class AnalyticsCreate(SchemaBase):
    total_queries: int = Field(ge=0)
    response_time: float = Field(ge=0)
    query_category: str = Field(min_length=1, max_length=120)
    user_id: UUID
    timestamp: datetime | None = None


class AnalyticsUpdate(SchemaBase):
    total_queries: int | None = Field(default=None, ge=0)
    response_time: float | None = Field(default=None, ge=0)
    query_category: str | None = Field(default=None, max_length=120)
    user_id: UUID | None = None
    timestamp: datetime | None = None


class AnalyticsResponse(SchemaBase):
    id: UUID
    total_queries: int
    response_time: float
    query_category: str
    user_id: UUID
    timestamp: datetime
