from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, Enum, ForeignKey, Float, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.common import UUIDPrimaryKeyMixin
from app.models.enums import ChatMessageSender

if TYPE_CHECKING:
    from app.models.chat_session import ChatSession


class ChatMessage(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "chat_messages"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    sender = mapped_column(
    Enum(
        ChatMessageSender,
        values_callable=lambda obj: [e.value for e in obj],
        name="chat_message_sender",
        native_enum=True,
    )
)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    response_time: Mapped[float | None] = mapped_column(Float, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)

    session: Mapped[ChatSession] = relationship(back_populates="messages")  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_chat_messages_session_id_timestamp", "session_id", "timestamp"),
    )
