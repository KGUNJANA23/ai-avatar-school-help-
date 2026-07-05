from functools import lru_cache

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings, get_settings


def normalize_database_url(database_url: str) -> str:
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return database_url


def create_async_engine_from_settings(settings: Settings | None = None) -> AsyncEngine | None:
    current_settings = settings or get_settings()
    if not current_settings.database_url:
        return None
    return create_async_engine(
        normalize_database_url(current_settings.database_url),
        echo=current_settings.debug,
        pool_pre_ping=True,
        pool_size=current_settings.database_pool_size,
        max_overflow=current_settings.database_max_overflow,
        pool_timeout=current_settings.database_pool_timeout,
        pool_recycle=current_settings.database_pool_recycle,
        connect_args={
            "prepared_statement_cache_size": 0,
            "statement_cache_size": 0,
        },
    )


def create_sessionmaker(engine: AsyncEngine | None) -> async_sessionmaker[AsyncSession] | None:
    if engine is None:
        return None
    return async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


@lru_cache(maxsize=1)
def get_database_resources() -> tuple[AsyncEngine | None, async_sessionmaker[AsyncSession] | None]:
    settings = get_settings()
    engine = create_async_engine_from_settings(settings)
    sessionmaker = create_sessionmaker(engine)
    return engine, sessionmaker


async def init_database(engine: AsyncEngine | None) -> None:
    if engine is None:
        return

    import app.models  # noqa: F401
    from app.database.base import Base

    try:
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
    except Exception:
        # Tables already exist (created via migrations) — this is fine
        pass


async def dispose_database(engine: AsyncEngine | None) -> None:
    if engine is None:
        return
    await engine.dispose()
