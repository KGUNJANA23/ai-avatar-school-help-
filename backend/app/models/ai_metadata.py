from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Text, String, Float, Integer, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import TimestampMixin, Base
from app.models.common import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class AIMetadata(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Model for storing AI request/response metadata."""
    
    __tablename__ = "ai_metadata"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    conversation_id: Mapped[UUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), nullable=True, index=True)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    response: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    latency: Mapped[float] = mapped_column(Float, nullable=False)
    tokens_used: Mapped[int] = mapped_column(Integer, nullable=True)
    temperature: Mapped[float] = mapped_column(Float, nullable=True)

    user: Mapped[User] = relationship(back_populates="ai_metadata")  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_ai_metadata_user_id_timestamp", "user_id", "created_at"),
        Index("ix_ai_metadata_provider_timestamp", "provider", "created_at"),
    )
