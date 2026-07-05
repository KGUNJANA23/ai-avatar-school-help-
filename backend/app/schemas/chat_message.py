from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models.enums import ChatMessageSender
from app.schemas.common import SchemaBase


class ChatMessageCreate(SchemaBase):
    session_id: UUID
    sender: ChatMessageSender
    message: str = Field(min_length=1)
    response_time: float | None = None


class ChatMessageUpdate(SchemaBase):
    sender: ChatMessageSender | None = None
    message: str | None = Field(default=None, min_length=1)
    response_time: float | None = None


class ChatMessageResponse(SchemaBase):
    id: UUID
    session_id: UUID
    sender: ChatMessageSender
    message: str
    response_time: float | None
    timestamp: datetime
