from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.common import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.chat_session import ChatSession


class TelephonyLog(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "telephony_logs"

    caller_number: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    session_id: Mapped[UUID] = mapped_column(ForeignKey("chat_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    call_duration: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    call_status: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    timestamp: Mapped[DateTime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)

    session: Mapped[ChatSession] = relationship(back_populates="telephony_logs")  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_telephony_logs_session_timestamp", "session_id", "timestamp"),
    )
