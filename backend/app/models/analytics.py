from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import DateTime, Float, ForeignKey, Index, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.common import UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class Analytics(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "analytics"

    total_queries: Mapped[int] = mapped_column(Integer, nullable=False, default=0, server_default=text("0"))
    response_time: Mapped[float] = mapped_column(Float, nullable=False)
    query_category: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp: Mapped[DateTime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), index=True)

    user: Mapped[User] = relationship(back_populates="analytics_entries")  # type: ignore[name-defined]

    __table_args__ = (
        Index("ix_analytics_user_timestamp", "user_id", "timestamp"),
    )
