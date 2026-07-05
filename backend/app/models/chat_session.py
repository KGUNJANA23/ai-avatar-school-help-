from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import Enum, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin
from app.models.common import UUIDPrimaryKeyMixin
from app.models.enums import ChatSessionStatus

if TYPE_CHECKING:
    from app.models.avatar_log import AvatarLog
    from app.models.chat_message import ChatMessage
    from app.models.feedback import Feedback
    from app.models.telephony_log import TelephonyLog
    from app.models.user import User


class ChatSession(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "chat_sessions"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_title: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    status: Mapped[ChatSessionStatus] = mapped_column(
    Enum(
        ChatSessionStatus,
        values_callable=lambda obj: [e.value for e in obj],
        name="chat_session_status",
        native_enum=True,
    ),
    nullable=False,
    default=ChatSessionStatus.ACTIVE,
    server_default="active",
    index=True,
)

    user: Mapped[User] = relationship(back_populates="chat_sessions")  # type: ignore[name-defined]
    messages: Mapped[list[ChatMessage]] = relationship(back_populates="session", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]
    avatar_logs: Mapped[list[AvatarLog]] = relationship(back_populates="session", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]
    telephony_logs: Mapped[list[TelephonyLog]] = relationship(back_populates="session", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]
    feedback_entries: Mapped[list[Feedback]] = relationship(back_populates="session", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_chat_sessions_user_id_status", "user_id", "status"),
    )
