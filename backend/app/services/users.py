from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from math import ceil
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import AccountStatus, UserRole
from app.repositories.user import UserRepository
from app.schemas.user import (
    PasswordChangeRequest,
    StatisticsResponse,
    UpdateProfileRequest,
    UpdateRoleRequest,
    UpdateStatusRequest,
    UserListResponse,
    UserProfileResponse,
    UserResponse,
)
from app.utils.security import hash_password, verify_password


@dataclass(slots=True)
class UserService:
    @staticmethod
    def _serialize_user(user) -> UserProfileResponse:
        return UserProfileResponse.model_validate(user)

    @staticmethod
    async def get_profile(current_user) -> UserProfileResponse:
        return UserService._serialize_user(current_user)

    @staticmethod
    async def update_profile(session: AsyncSession, current_user, payload: UpdateProfileRequest) -> UserProfileResponse:
        updates = payload.model_dump(exclude_unset=True)
        email = updates.get("email")
        if email and email.lower() != current_user.email.lower() and await UserRepository.email_exists(session, email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
        phone_number = updates.get("phone_number")
        if phone_number and not UserService._is_valid_phone(phone_number):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid phone number")
        if "email" in updates and isinstance(updates["email"], str):
            updates["email"] = updates["email"].lower()

        user = await UserRepository.update_user(session, current_user.id, updates)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        await session.commit()
        await session.refresh(user)
        return UserService._serialize_user(user)

    @staticmethod
    async def update_profile_picture(session: AsyncSession, current_user, file: UploadFile) -> UserProfileResponse:
        if not file.content_type or not file.content_type.startswith("image/"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Profile picture must be an image")
        from app.utils.files import save_profile_picture

        path = await save_profile_picture(file, current_user.id)
        user = await UserRepository.update_user(session, current_user.id, {"profile_picture": path})
        await session.commit()
        await session.refresh(user)
        return UserService._serialize_user(user)

    @staticmethod
    async def change_password(session: AsyncSession, current_user, payload: PasswordChangeRequest) -> dict[str, str]:
        if not verify_password(payload.current_password, current_user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect")
        if verify_password(payload.new_password, current_user.password_hash):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New password must be different")

        user = await UserRepository.update_user(
            session,
            current_user.id,
            {"password_hash": hash_password(payload.new_password)},
        )
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        await session.commit()
        return {"message": "Password changed successfully"}

    @staticmethod
    async def list_users(
        session: AsyncSession,
        *,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = "created_at",
        sort_order: str = "desc",
        search: str | None = None,
        role: UserRole | None = None,
        status_filter: AccountStatus | None = None,
    ) -> UserListResponse:
        users, total = await UserRepository.list_users(
            session,
            page=page,
            page_size=page_size,
            sort_by=sort_by,
            sort_order=sort_order,
            search=search,
            role=role,
            status=status_filter,
            include_deleted=True,
        )
        items = [UserService._serialize_user(user) for user in users]
        pages = ceil(total / page_size) if total else 0
        return UserListResponse(items=items, total=total, page=page, page_size=page_size, pages=pages)

    @staticmethod
    async def search_users(session: AsyncSession, search: str) -> list[UserProfileResponse]:
        users = await UserRepository.search_users(session, search, include_deleted=False)
        return [UserService._serialize_user(user) for user in users]

    @staticmethod
    async def get_user(session: AsyncSession, user_id: UUID) -> UserProfileResponse:
        user = await UserRepository.get_by_id(session, user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        return UserService._serialize_user(user)

    @staticmethod
    async def update_user(session: AsyncSession, user_id: UUID, payload) -> UserProfileResponse:
        updates = payload.model_dump(exclude_unset=True)
        if "email" in updates and isinstance(updates["email"], str):
            updates["email"] = updates["email"].lower()
        if "phone_number" in updates and updates["phone_number"] and not UserService._is_valid_phone(updates["phone_number"]):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Invalid phone number")
        if "email" in updates and await UserRepository.email_exists(session, updates["email"]):
            existing_user = await UserRepository.get_by_email(session, updates["email"])
            if existing_user and existing_user.id != user_id:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

        user = await UserRepository.update_user(session, user_id, updates)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        await session.commit()
        await session.refresh(user)
        return UserService._serialize_user(user)

    @staticmethod
    async def update_role(session: AsyncSession, user_id: UUID, payload: UpdateRoleRequest) -> UserProfileResponse:
        user = await UserRepository.update_user(session, user_id, {"role": payload.role})
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        await session.commit()
        await session.refresh(user)
        return UserService._serialize_user(user)

    @staticmethod
    async def update_status(session: AsyncSession, user_id: UUID, payload: UpdateStatusRequest) -> UserProfileResponse:
        updates = {"account_status": payload.status, "is_active": payload.status == AccountStatus.ACTIVE}
        if payload.status == AccountStatus.DELETED:
            updates["deleted_at"] = datetime.now(timezone.utc)
        else:
            updates["deleted_at"] = None
        user = await UserRepository.update_user(session, user_id, updates)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        await session.commit()
        await session.refresh(user)
        return UserService._serialize_user(user)

    @staticmethod
    async def soft_delete_user(session: AsyncSession, user_id: UUID) -> dict[str, str]:
        user = await UserRepository.update_user(
            session,
            user_id,
            {"account_status": AccountStatus.DELETED, "is_active": False, "deleted_at": datetime.now(timezone.utc)},
        )
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        await session.commit()
        return {"message": "User deleted successfully"}

    @staticmethod
    async def reset_password(session: AsyncSession, user_id: UUID, new_password: str) -> dict[str, str]:
        if not UserService._is_strong_password(new_password):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Weak password")
        user = await UserRepository.update_user(session, user_id, {"password_hash": hash_password(new_password)})
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
        await session.commit()
        return {"message": "Password reset successfully"}

    @staticmethod
    async def statistics(session: AsyncSession) -> StatisticsResponse:
        data = await UserRepository.count_statistics(session)
        return StatisticsResponse(**data)

    @staticmethod
    def _is_valid_phone(phone_number: str) -> bool:
        digits = "".join(char for char in phone_number if char.isdigit())
        return 7 <= len(digits) <= 15

    @staticmethod
    def _is_strong_password(password: str) -> bool:
        if len(password) < 8:
            return False
        return any(char.islower() for char in password) and any(char.isupper() for char in password) and any(char.isdigit() for char in password)