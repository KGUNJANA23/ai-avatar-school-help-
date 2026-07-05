from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Select, case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import AccountStatus, UserRole
from app.models.user import User
from app.repositories.base import AsyncRepository


class UserRepository(AsyncRepository[User]):
    model = User
    searchable_fields = ("full_name", "email", "phone_number")

    @classmethod
    async def create_user(cls, session: AsyncSession, data) -> User:
        return await cls.create(session, data)

    @classmethod
    async def get_by_email(cls, session: AsyncSession, email: str) -> User | None:
        result = await session.execute(select(cls.model).where(cls.model.email == email.lower()))
        return result.scalar_one_or_none()

    @classmethod
    async def get_by_id(cls, session: AsyncSession, user_id) -> User | None:
        return await cls.get(session, user_id)

    @classmethod
    async def update_user(cls, session: AsyncSession, user_id, data) -> User | None:
        return await cls.update(session, user_id, data)

    @classmethod
    async def email_exists(cls, session: AsyncSession, email: str) -> bool:
        existing_user = await cls.get_by_email(session, email)
        return existing_user is not None

    @classmethod
    def _apply_filters(
        cls,
        query: Select,
        *,
        search: str | None = None,
        role: UserRole | None = None,
        status: AccountStatus | None = None,
        include_deleted: bool = False,
    ) -> Select:
        conditions = []
        if not include_deleted:
            conditions.append(cls.model.deleted_at.is_(None))
        if search:
            pattern = f"%{search}%"
            conditions.append(
                or_(
                    cls.model.full_name.ilike(pattern),
                    cls.model.email.ilike(pattern),
                    cls.model.phone_number.ilike(pattern),
                )
            )
        if role is not None:
            conditions.append(cls.model.role == role)
        if status is not None:
            conditions.append(cls.model.account_status == status)
        if conditions:
            query = query.where(*conditions)
        return query

    @classmethod
    async def list_users(
        cls,
        session: AsyncSession,
        *,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        search: str | None = None,
        role: UserRole | None = None,
        status: AccountStatus | None = None,
        include_deleted: bool = False,
    ) -> tuple[list[User], int]:
        query = select(cls.model)
        query = cls._apply_filters(query, search=search, role=role, status=status, include_deleted=include_deleted)

        sort_column = getattr(cls.model, sort_by, cls.model.created_at)
        if sort_order.lower() == "desc":
            query = query.order_by(sort_column.desc())
        else:
            query = query.order_by(sort_column.asc())

        offset = max(page - 1, 0) * page_size
        items_result = await session.execute(query.offset(offset).limit(page_size))
        total = await cls.count_users(session, search=search, role=role, status=status, include_deleted=include_deleted)
        return list(items_result.scalars().all()), total

    @classmethod
    async def search_users(cls, session: AsyncSession, search: str, **filters: Any) -> list[User]:
        query = select(cls.model)
        query = cls._apply_filters(query, search=search, **filters)
        result = await session.execute(query.order_by(cls.model.full_name.asc()))
        return list(result.scalars().all())

    @classmethod
    async def filter_users(
        cls,
        session: AsyncSession,
        *,
        role: UserRole | None = None,
        status: AccountStatus | None = None,
        include_deleted: bool = False,
    ) -> list[User]:
        query = select(cls.model)
        query = cls._apply_filters(query, role=role, status=status, include_deleted=include_deleted)
        result = await session.execute(query.order_by(cls.model.created_at.desc()))
        return list(result.scalars().all())

    @classmethod
    async def count_users(
        cls,
        session: AsyncSession,
        *,
        search: str | None = None,
        role: UserRole | None = None,
        status: AccountStatus | None = None,
        include_deleted: bool = False,
    ) -> int:
        query = select(func.count()).select_from(cls.model)
        query = cls._apply_filters(query, search=search, role=role, status=status, include_deleted=include_deleted)
        result = await session.execute(query)
        return int(result.scalar_one())

    @classmethod
    async def count_statistics(cls, session: AsyncSession) -> dict[str, int]:
        total_result = await session.execute(select(func.count()).select_from(cls.model).where(cls.model.deleted_at.is_(None)))
        active_result = await session.execute(
            select(func.count()).select_from(cls.model).where(cls.model.deleted_at.is_(None), cls.model.account_status == AccountStatus.ACTIVE)
        )
        role_result = await session.execute(
            select(
                func.count().label("total_users"),
                func.sum(case((cls.model.role == UserRole.STUDENT, 1), else_=0)).label("students"),
                func.sum(case((cls.model.role == UserRole.PARENT, 1), else_=0)).label("parents"),
                func.sum(case((cls.model.role == UserRole.TEACHER, 1), else_=0)).label("teachers"),
                func.sum(case((cls.model.role == UserRole.ADMIN, 1), else_=0)).label("admins"),
            ).where(cls.model.deleted_at.is_(None))
        )
        totals = role_result.one()
        return {
            "total_users": int(total_result.scalar_one()),
            "active_users": int(active_result.scalar_one()),
            "students": int(totals.students or 0),
            "parents": int(totals.parents or 0),
            "teachers": int(totals.teachers or 0),
            "admins": int(totals.admins or 0),
        }

    @classmethod
    async def set_last_login(cls, session: AsyncSession, user_id) -> None:
        await session.execute(update(cls.model).where(cls.model.id == user_id).values(last_login=datetime.now(timezone.utc)))
        await session.flush()
