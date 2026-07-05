from __future__ import annotations
print("LOADING USER MODEL")

from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import Boolean, DateTime, Enum, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import TimestampMixin
from app.database.base import Base
from app.models.common import UUIDPrimaryKeyMixin
from app.models.enums import AccountStatus, UserRole

if TYPE_CHECKING:
    from app.models.ai_metadata import AIMetadata
    from app.models.analytics import Analytics
    from app.models.chat_session import ChatSession
    from app.models.conversation import Conversation
    from app.models.feedback import Feedback
    from app.models.knowledge_base import KnowledgeBase
    from app.models.memory import Memory
    from app.models.refresh_token import RefreshToken


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "users"
    full_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole,
    values_callable=lambda obj: [e.value for e in obj],
    name="user_role",
    native_enum=True,),
        nullable=False,
        default=UserRole.STUDENT,
        server_default=text("'student'"),
    )
    phone_number: Mapped[str | None] = mapped_column(String(32), nullable=True, unique=True, index=True)
    profile_picture: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    preferred_language: Mapped[str | None] = mapped_column(String(32), nullable=True, default="en", server_default=text("'en'"))
    account_status: Mapped[AccountStatus] = mapped_column(
        Enum(AccountStatus,
    values_callable=lambda obj: [e.value for e in obj],
    name="account_status",
    native_enum=True,),
        nullable=False,
        default=AccountStatus.ACTIVE,
        server_default=text("'active'"),
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default=text("true"))
    last_login: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True, index=True)

    chat_sessions: Mapped[list[ChatSession]] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]
    conversations: Mapped[list[Conversation]] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]
    memories: Mapped[list[Memory]] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]
    ai_metadata: Mapped[list[AIMetadata]] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]
    analytics_entries: Mapped[list[Analytics]] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]
    feedback_entries: Mapped[list[Feedback]] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]
    uploaded_knowledge_items: Mapped[list[KnowledgeBase]] = relationship(back_populates="uploaded_by_user")  # type: ignore[name-defined]
    refresh_tokens: Mapped[list[RefreshToken]] = relationship(back_populates="user", cascade="all, delete-orphan", passive_deletes=True)  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_users_full_name_email", "full_name", "email"),
        Index("ix_users_account_status_role", "account_status", "role"),
    )
