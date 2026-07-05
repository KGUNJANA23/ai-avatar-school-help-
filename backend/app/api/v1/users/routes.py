from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, require_admin
from app.database.session import get_db_session
from app.models.enums import AccountStatus, UserRole
from app.schemas.user import (
    PasswordChangeRequest,
    StatisticsResponse,
    UpdateProfileRequest,
    UpdateRoleRequest,
    UpdateStatusRequest,
    UserListResponse,
    UserProfileResponse,
)
from app.services.users import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserProfileResponse)
async def get_me(current_user=Depends(get_current_active_user)) -> UserProfileResponse:
    return await UserService.get_profile(current_user)


@router.put("/me", response_model=UserProfileResponse)
async def update_me(
    payload: UpdateProfileRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> UserProfileResponse:
    return await UserService.update_profile(session, current_user, payload)


@router.post("/me/profile-picture", response_model=UserProfileResponse)
async def upload_profile_picture(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> UserProfileResponse:
    return await UserService.update_profile_picture(session, current_user, file)


@router.put("/change-password")
async def change_password(
    payload: PasswordChangeRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
):
    return await UserService.change_password(session, current_user, payload)


@router.get("", response_model=UserListResponse, dependencies=[Depends(require_admin)])
async def list_users(
    session: AsyncSession = Depends(get_db_session),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    sort_by: str = Query(default="created_at"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$"),
    search: str | None = Query(default=None),
    role: UserRole | None = Query(default=None),
    status_filter: AccountStatus | None = Query(default=None, alias="status"),
) -> UserListResponse:
    return await UserService.list_users(
        session,
        page=page,
        page_size=page_size,
        sort_by=sort_by,
        sort_order=sort_order,
        search=search,
        role=role,
        status_filter=status_filter,
    )


@router.get("/statistics", response_model=StatisticsResponse, dependencies=[Depends(require_admin)])
async def statistics(session: AsyncSession = Depends(get_db_session)) -> StatisticsResponse:
    return await UserService.statistics(session)


@router.get("/search", response_model=list[UserProfileResponse], dependencies=[Depends(require_admin)])
async def search_users(session: AsyncSession = Depends(get_db_session), q: str = Query(min_length=1)) -> list[UserProfileResponse]:
    return await UserService.search_users(session, q)


@router.get("/{user_id}", response_model=UserProfileResponse, dependencies=[Depends(require_admin)])
async def get_user(user_id: UUID, session: AsyncSession = Depends(get_db_session)) -> UserProfileResponse:
    return await UserService.get_user(session, user_id)


@router.put("/{user_id}", response_model=UserProfileResponse, dependencies=[Depends(require_admin)])
async def update_user(user_id: UUID, payload: UpdateProfileRequest, session: AsyncSession = Depends(get_db_session)) -> UserProfileResponse:
    return await UserService.update_user(session, user_id, payload)


@router.delete("/{user_id}", dependencies=[Depends(require_admin)])
async def delete_user(user_id: UUID, session: AsyncSession = Depends(get_db_session)):
    return await UserService.soft_delete_user(session, user_id)


@router.put("/{user_id}/status", response_model=UserProfileResponse, dependencies=[Depends(require_admin)])
async def update_status(user_id: UUID, payload: UpdateStatusRequest, session: AsyncSession = Depends(get_db_session)) -> UserProfileResponse:
    return await UserService.update_status(session, user_id, payload)


@router.put("/{user_id}/role", response_model=UserProfileResponse, dependencies=[Depends(require_admin)])
async def update_role(user_id: UUID, payload: UpdateRoleRequest, session: AsyncSession = Depends(get_db_session)) -> UserProfileResponse:
    return await UserService.update_role(session, user_id, payload)


@router.put("/{user_id}/reset-password", dependencies=[Depends(require_admin)])
async def reset_password(user_id: UUID, new_password: str = Form(..., min_length=8), session: AsyncSession = Depends(get_db_session)):
    return await UserService.reset_password(session, user_id, new_password)