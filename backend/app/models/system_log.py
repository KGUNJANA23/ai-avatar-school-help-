from sqlalchemy import Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin
from app.models.common import UUIDPrimaryKeyMixin


class SystemLog(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "system_logs"

    log_level: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    module: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    message: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        Index("ix_system_logs_level_module_created_at", "log_level", "module", "created_at"),
    )
