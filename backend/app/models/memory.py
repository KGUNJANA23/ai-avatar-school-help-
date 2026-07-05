from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, ForeignKey, Text, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import TimestampMixin, Base
from app.models.common import UUIDPrimaryKeyMixin
from app.models.enums import MemoryCategory, MemoryImportance

if TYPE_CHECKING:
    from app.models.user import User


class Memory(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Model for storing user memories and context information."""
    
    __tablename__ = "memories"

    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[MemoryCategory] = mapped_column(
        nullable=False,
        index=True,
    )
    importance: Mapped[MemoryImportance] = mapped_column(
        nullable=False,
        index=True,
        default=MemoryImportance.MEDIUM,
    )

    user: Mapped[User] = relationship(back_populates="memories")  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_memories_user_id_category", "user_id", "category"),
        Index("ix_memories_user_id_importance", "user_id", "importance"),
        Index("ix_memories_user_id_created_at", "user_id", "created_at"),
    )
