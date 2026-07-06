from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.refresh_token import RefreshToken
from app.repositories.base import AsyncRepository


class RefreshTokenRepository(AsyncRepository[RefreshToken]):
    model = RefreshToken
    searchable_fields = ()

    @classmethod
    async def get_by_jti(cls, session: AsyncSession, jti: str) -> RefreshToken | None:
        result = await session.execute(select(cls.model).where(cls.model.jti == jti))
        return result.scalar_one_or_none()

    @classmethod
    async def get_valid_by_jti(cls, session: AsyncSession, jti: str) -> RefreshToken | None:
        """Return a token only if it exists, is not revoked, and has not expired."""
        now = datetime.now(timezone.utc)
        result = await session.execute(
            select(cls.model)
            .where(cls.model.jti == jti)
            .where(cls.model.revoked_at.is_(None))
            .where(cls.model.expires_at > now)
        )
        return result.scalar_one_or_none()

    @classmethod
    async def revoke_by_jti(cls, session: AsyncSession, jti: str, *, reason: str | None = None) -> RefreshToken | None:
        revoked_at = datetime.now(timezone.utc)
        await session.execute(
            update(cls.model)
            .where(cls.model.jti == jti)
            .values(revoked_at=revoked_at, revoked_reason=reason)
        )
        await session.flush()
        return await cls.get_by_jti(session, jti)

    @classmethod
    async def revoke_all_for_user(cls, session: AsyncSession, user_id: UUID, *, reason: str | None = None) -> int:
        revoked_at = datetime.now(timezone.utc)
        result = await session.execute(
            update(cls.model)
            .where(cls.model.user_id == user_id)
            .where(cls.model.revoked_at.is_(None))
            .values(revoked_at=revoked_at, revoked_reason=reason)
        )
        await session.flush()
        return int(result.rowcount or 0)
