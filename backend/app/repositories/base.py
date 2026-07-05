from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Generic, TypeVar
from uuid import UUID

from sqlalchemy import delete, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

ModelT = TypeVar("ModelT")


class AsyncRepository(Generic[ModelT]):
    model: type[ModelT]
    searchable_fields: tuple[str, ...] = ()

    @classmethod
    def _as_dict(cls, data: Any) -> dict[str, Any]:
        if data is None:
            return {}
        if isinstance(data, Mapping):
            return dict(data)
        if hasattr(data, "model_dump"):
            return data.model_dump(exclude_unset=True)
        if hasattr(data, "dict"):
            return data.dict(exclude_unset=True)
        return dict(data)

    @classmethod
    async def create(cls, session: AsyncSession, data: Any) -> ModelT:
        instance = cls.model(**cls._as_dict(data))
        session.add(instance)
        await session.flush()
        await session.refresh(instance)
        return instance

    @classmethod
    async def get(cls, session: AsyncSession, object_id: UUID) -> ModelT | None:
        return await session.get(cls.model, object_id)

    @classmethod
    async def list(
        cls,
        session: AsyncSession,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> list[ModelT]:
        result = await session.execute(select(cls.model).offset(offset).limit(limit))
        return list(result.scalars().all())

    @classmethod
    async def update(cls, session: AsyncSession, object_id: UUID, data: Any) -> ModelT | None:
        values = cls._as_dict(data)
        if not values:
            return await cls.get(session, object_id)

        await session.execute(update(cls.model).where(cls.model.id == object_id).values(**values))
        await session.flush()
        return await cls.get(session, object_id)

    @classmethod
    async def delete(cls, session: AsyncSession, object_id: UUID) -> bool:
        result = await session.execute(delete(cls.model).where(cls.model.id == object_id))
        return bool(result.rowcount)

    @classmethod
    async def search(
        cls,
        session: AsyncSession,
        term: str,
        *,
        offset: int = 0,
        limit: int = 100,
    ) -> list[ModelT]:
        if not cls.searchable_fields or not term:
            return await cls.list(session, offset=offset, limit=limit)

        clauses = []
        for field_name in cls.searchable_fields:
            column = getattr(cls.model, field_name, None)
            if column is not None:
                clauses.append(column.ilike(f"%{term}%"))

        if not clauses:
            return await cls.list(session, offset=offset, limit=limit)

        query = select(cls.model).where(or_(*clauses)).offset(offset).limit(limit)
        result = await session.execute(query)
        return list(result.scalars().all())
