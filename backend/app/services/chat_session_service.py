from __future__ import annotations

from math import ceil
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import ChatMessageSender, ChatSessionStatus
from app.repositories.chat_message import ChatMessageRepository
from app.repositories.chat_session import ChatSessionRepository
from app.schemas.chat_message import ChatMessageResponse
from app.schemas.chat_session import (
    ChatSessionResponse,
    MessageListResponse,
    SessionListResponse,
    SessionUpdateRequest,
)


class ChatSessionService:

    @staticmethod
    async def create_session(
        db: AsyncSession,
        user_id: UUID,
        title: str,
    ) -> ChatSessionResponse:
        """Create a new session owned by user_id."""
        title = title.strip() or "New Chat"
        chat_session = await ChatSessionRepository.create_for_user(db, user_id, title)
        await db.commit()
        await db.refresh(chat_session)
        return ChatSessionResponse.model_validate(chat_session)

    @staticmethod
    async def list_sessions(
        db: AsyncSession,
        user_id: UUID,
        *,
        page: int = 1,
        page_size: int = 20,
        filter_status: ChatSessionStatus | None = None,
    ) -> SessionListResponse:
        """Return paginated sessions for user_id."""
        sessions, total = await ChatSessionRepository.list_for_user(
            db, user_id, page=page, page_size=page_size, status=filter_status
        )
        pages = ceil(total / page_size) if total else 0
        return SessionListResponse(
            items=[ChatSessionResponse.model_validate(s) for s in sessions],
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )

    @staticmethod
    async def get_session(
        db: AsyncSession,
        session_id: UUID,
        user_id: UUID,
    ) -> ChatSessionResponse:
        """Fetch one session. Raises 404 if missing, 403 if not owner."""
        chat_session = await ChatSessionService._require_owned_session(db, session_id, user_id)
        return ChatSessionResponse.model_validate(chat_session)

    @staticmethod
    async def update_session(
        db: AsyncSession,
        session_id: UUID,
        user_id: UUID,
        payload: SessionUpdateRequest,
    ) -> ChatSessionResponse:
        """Update session title / status. Raises 404/403 on bad ownership."""
        await ChatSessionService._require_owned_session(db, session_id, user_id)

        updates = payload.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="No fields provided for update.",
            )

        chat_session = await ChatSessionRepository.update_session(db, session_id, updates)
        if chat_session is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
        await db.commit()
        await db.refresh(chat_session)
        return ChatSessionResponse.model_validate(chat_session)

    @staticmethod
    async def delete_session(
        db: AsyncSession,
        session_id: UUID,
        user_id: UUID,
    ) -> None:
        """Delete session (cascades messages). Raises 404/403 on bad ownership."""
        await ChatSessionService._require_owned_session(db, session_id, user_id)
        deleted = await ChatSessionRepository.delete(db, session_id)
        if not deleted:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found.")
        await db.commit()

    @staticmethod
    async def save_message(
        db: AsyncSession,
        session_id: UUID,
        user_id: UUID,
        sender: ChatMessageSender,
        message: str,
        response_time: float | None = None,
    ) -> ChatMessageResponse:
        """Save a message to an owned session."""
        await ChatSessionService._require_owned_session(db, session_id, user_id)

        msg = await ChatMessageRepository.save(
            db,
            session_id=session_id,
            sender=sender,
            message=message,
            response_time=response_time,
        )
        await db.commit()
        await db.refresh(msg)
        return ChatMessageResponse.model_validate(msg)

    @staticmethod
    async def get_messages(
        db: AsyncSession,
        session_id: UUID,
        user_id: UUID,
        *,
        page: int = 1,
        page_size: int = 50,
    ) -> MessageListResponse:
        """Return paginated messages for an owned session."""
        await ChatSessionService._require_owned_session(db, session_id, user_id)

        messages, total = await ChatMessageRepository.list_for_session(
            db, session_id, page=page, page_size=page_size
        )
        pages = ceil(total / page_size) if total else 0
        return MessageListResponse(
            items=[ChatMessageResponse.model_validate(m) for m in messages],
            total=total,
            page=page,
            page_size=page_size,
            pages=pages,
        )

    @staticmethod
    async def _require_owned_session(db: AsyncSession, session_id: UUID, user_id: UUID):
        """Return the ChatSession if owned by user_id, else raise 404/403."""
        chat_session = await ChatSessionRepository.get_by_id(db, session_id)
        if chat_session is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Session not found.",
            )
        if chat_session.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this session.",
            )
        return chat_session
