from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models.enums import ChatSessionStatus
from app.schemas.chat_message import ChatMessageResponse
from app.schemas.common import SchemaBase


class ChatSessionCreate(SchemaBase):
    user_id: UUID
    session_title: str = Field(min_length=1, max_length=255)
    status: ChatSessionStatus = ChatSessionStatus.ACTIVE


class ChatSessionUpdate(SchemaBase):
    session_title: str | None = Field(default=None, max_length=255)
    status: ChatSessionStatus | None = None


class SessionUpdateRequest(SchemaBase):
    """Payload accepted by PATCH /chat/sessions/{id}."""

    session_title: str | None = Field(default=None, min_length=1, max_length=255)
    status: ChatSessionStatus | None = None


class ChatSessionResponse(SchemaBase):
    id: UUID
    user_id: UUID
    session_title: str
    status: ChatSessionStatus
    created_at: datetime
    updated_at: datetime


class SessionListResponse(SchemaBase):
    """Paginated list of chat sessions."""

    items: list[ChatSessionResponse]
    total: int
    page: int
    page_size: int
    pages: int


class MessageListResponse(SchemaBase):
    """Paginated list of chat messages."""

    items: list[ChatMessageResponse]
    total: int
    page: int
    page_size: int
    pages: int
