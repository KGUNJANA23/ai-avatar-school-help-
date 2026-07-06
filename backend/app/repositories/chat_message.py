from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.chat_message import ChatMessage
from app.models.enums import ChatMessageSender
from app.repositories.base import AsyncRepository


class ChatMessageRepository(AsyncRepository[ChatMessage]):
    model = ChatMessage
    searchable_fields = ("message",)

    # ------------------------------------------------------------------
    # List / count
    # ------------------------------------------------------------------

    @classmethod
    async def list_for_session(
        cls,
        session: AsyncSession,
        session_id: UUID,
        *,
        page: int = 1,
        page_size: int = 50,
    ) -> tuple[list[ChatMessage], int]:
        """Return paginated messages for *session_id*, ordered oldest first."""
        base = select(cls.model).where(cls.model.session_id == session_id)

        count_q = select(func.count()).select_from(base.subquery())
        total: int = int((await session.execute(count_q)).scalar_one())

        offset = max(page - 1, 0) * page_size
        rows = await session.execute(
            base.order_by(cls.model.timestamp.asc()).offset(offset).limit(page_size)
        )
        return list(rows.scalars().all()), total

    @classmethod
    async def count_for_session(cls, session: AsyncSession, session_id: UUID) -> int:
        result = await session.execute(
            select(func.count()).select_from(cls.model).where(cls.model.session_id == session_id)
        )
        return int(result.scalar_one())

    # ------------------------------------------------------------------
    # Mutations
    # ------------------------------------------------------------------

    @classmethod
    async def save(
        cls,
        session: AsyncSession,
        session_id: UUID,
        sender: ChatMessageSender,
        message: str,
        response_time: float | None = None,
    ) -> ChatMessage:
        """Create and flush a new message. Caller commits."""
        return await cls.create(
            session,
            {
                "session_id": session_id,
                "sender": sender,
                "message": message,
                "response_time": response_time,
            },
        )
