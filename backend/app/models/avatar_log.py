from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.common import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.chat_session import ChatSession


class AvatarLog(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "avatar_logs"

    session_id: Mapped[UUID] = mapped_column(ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    avatar_state: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    generated_voice: Mapped[str | None] = mapped_column(String(255), nullable=True)
    response_latency: Mapped[float | None] = mapped_column(Float, nullable=True)
    timestamp: Mapped[DateTime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)

    session: Mapped[ChatSession] = relationship(back_populates="avatar_logs")  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_avatar_logs_session_timestamp", "session_id", "timestamp"),
    )
