from collections.abc import AsyncIterator

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database.database import get_database_resources


def get_sessionmaker() -> async_sessionmaker[AsyncSession] | None:
    _, sessionmaker = get_database_resources()
    return sessionmaker


async def get_db_session() -> AsyncIterator[AsyncSession]:
    _, sessionmaker = get_database_resources()
    if sessionmaker is None:
        raise HTTPException(
            status_code=500,
            detail="Database connection is not configured.",
        )

    async with sessionmaker() as session:
        yield session
