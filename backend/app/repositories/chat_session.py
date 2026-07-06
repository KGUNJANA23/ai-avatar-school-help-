from __future__ import annotations

from math import ceil
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat_session import ChatSession
from app.models.enums import ChatSessionStatus
from app.repositories.base import AsyncRepository


class ChatSessionRepository(AsyncRepository[ChatSession]):
    model = ChatSession
    searchable_fields = ("session_title",)

    # ------------------------------------------------------------------
    # List
    # ------------------------------------------------------------------

    @classmethod
    async def list_for_user(
        cls,
        session: AsyncSession,
        user_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
        status: ChatSessionStatus | None = None,
    ) -> tuple[list[ChatSession], int]:
        """Return paginated sessions owned by *user_id*, newest first."""
        base = select(cls.model).where(cls.model.user_id == user_id)
        if status is not None:
            base = base.where(cls.model.status == status)

        count_q = select(func.count()).select_from(base.subquery())
        total: int = int((await session.execute(count_q)).scalar_one())

        offset = max(page - 1, 0) * page_size
        rows = await session.execute(
            base.order_by(cls.model.updated_at.desc()).offset(offset).limit(page_size)
        )
        return list(rows.scalars().all()), total

    # ------------------------------------------------------------------
    # Single-record helpers
    # ------------------------------------------------------------------

    @classmethod
    async def get_for_user(
        cls,
        session: AsyncSession,
        session_id: UUID,
        user_id: UUID,
    ) -> ChatSession | None:
        """Return the session only if it belongs to *user_id*."""
        result = await session.execute(
            select(cls.model)
            .where(cls.model.id == session_id)
            .where(cls.model.user_id == user_id)
        )
        return result.scalar_one_or_none()

    @classmethod
    async def get_by_id(
        cls,
        session: AsyncSession,
        session_id: UUID,
    ) -> ChatSession | None:
        """Return the session regardless of owner (use for admin / internal)."""
        return await cls.get(session, session_id)

    # ------------------------------------------------------------------
    # Mutations
    # ------------------------------------------------------------------

    @classmethod
    async def create_for_user(
        cls,
        session: AsyncSession,
        user_id: UUID,
        title: str,
    ) -> ChatSession:
        """Create a new session owned by *user_id* and flush (no commit)."""
        return await cls.create(session, {"user_id": user_id, "session_title": title})

    @classmethod
    async def update_session(
        cls,
        session: AsyncSession,
        session_id: UUID,
        data: dict,
    ) -> ChatSession | None:
        return await cls.update(session, session_id, data)
