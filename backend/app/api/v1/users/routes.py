from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user, require_admin
from app.database.session import get_db_session
from app.models.enums import AccountStatus, UserRole
from app.schemas.auth import AuthMessageResponse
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


@router.get(
    "/me",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user profile",
    description="Retrieves the detailed profile information for the currently active user.",
    responses={
        200: {"description": "Profile retrieved successfully", "model": UserProfileResponse},
        401: {"description": "Not authenticated"},
        404: {"description": "User profile not found"},
    },
)
async def get_me(current_user=Depends(get_current_active_user)) -> UserProfileResponse:
    return await UserService.get_profile(current_user)


@router.put(
    "/me",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update current user profile",
    description="Updates the profile fields of the currently active authenticated user.",
    responses={
        200: {"description": "Profile updated successfully", "model": UserProfileResponse},
        400: {"description": "Invalid input parameters or duplicate email"},
        401: {"description": "Not authenticated"},
    },
)
async def update_me(
    payload: UpdateProfileRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> UserProfileResponse:
    return await UserService.update_profile(session, current_user, payload)


@router.post(
    "/me/profile-picture",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Upload profile picture",
    description="Uploads a new profile picture file (JPEG, PNG, etc.) and updates the user's avatar URL.",
    responses={
        200: {"description": "Profile picture updated successfully", "model": UserProfileResponse},
        400: {"description": "File is invalid or not an image"},
        401: {"description": "Not authenticated"},
    },
)
async def upload_profile_picture(
    file: UploadFile = File(...),
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> UserProfileResponse:
    return await UserService.update_profile_picture(session, current_user, file)


@router.put(
    "/change-password",
    response_model=AuthMessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Change user password",
    description="Changes the currently active user's password, verifying their old password first.",
    responses={
        200: {"description": "Password changed successfully", "model": AuthMessageResponse},
        400: {"description": "Invalid old password or weak new password"},
        401: {"description": "Not authenticated"},
    },
)
async def change_password(
    payload: PasswordChangeRequest,
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> AuthMessageResponse:
    result = await UserService.change_password(session, current_user, payload)
    return AuthMessageResponse(message=result.get("message", "Password changed successfully"))


@router.get(
    "",
    response_model=UserListResponse,
    status_code=status.HTTP_200_OK,
    summary="List all users",
    description="Retrieves a paginated list of all users. Admin privileges required.",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Users retrieved successfully", "model": UserListResponse},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — Admin privileges required"},
    },
)
async def list_users(
    session: AsyncSession = Depends(get_db_session),
    page: int = Query(default=1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
    sort_by: str = Query(default="created_at", description="Field to sort users by"),
    sort_order: str = Query(default="desc", pattern="^(asc|desc)$", description="Sort direction"),
    search: str | None = Query(default=None, description="Search term for name or email"),
    role: UserRole | None = Query(default=None, description="Filter by user role"),
    status_filter: AccountStatus | None = Query(default=None, alias="status", description="Filter by account status"),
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


@router.get(
    "/statistics",
    response_model=StatisticsResponse,
    status_code=status.HTTP_200_OK,
    summary="Get user statistics",
    description="Retrieves system-wide user statistics, including counts by role and active status. Admin privileges required.",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Statistics retrieved successfully", "model": StatisticsResponse},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — Admin privileges required"},
    },
)
async def statistics(session: AsyncSession = Depends(get_db_session)) -> StatisticsResponse:
    return await UserService.statistics(session)


@router.get(
    "/search",
    response_model=list[UserProfileResponse],
    status_code=status.HTTP_200_OK,
    summary="Search users",
    description="Performs a fast text search query against user profiles. Admin privileges required.",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Search successful", "model": list[UserProfileResponse]},
        400: {"description": "Invalid query parameters"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — Admin privileges required"},
    },
)
async def search_users(
    session: AsyncSession = Depends(get_db_session),
    q: str = Query(min_length=1, description="Query string to search name or email"),
) -> list[UserProfileResponse]:
    return await UserService.search_users(session, q)


@router.get(
    "/{user_id}",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Get user details by ID",
    description="Retrieves profile information for a specific user ID. Admin privileges required.",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "User profile found", "model": UserProfileResponse},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — Admin privileges required"},
        404: {"description": "User not found"},
    },
)
async def get_user(
    user_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> UserProfileResponse:
    return await UserService.get_user(session, user_id)


@router.put(
    "/{user_id}",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update specific user",
    description="Updates the profile settings for a specific user ID. Admin privileges required.",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "User profile updated successfully", "model": UserProfileResponse},
        400: {"description": "Invalid input parameters"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — Admin privileges required"},
        404: {"description": "User not found"},
    },
)
async def update_user(
    user_id: UUID,
    payload: UpdateProfileRequest,
    session: AsyncSession = Depends(get_db_session),
) -> UserProfileResponse:
    return await UserService.update_user(session, user_id, payload)


@router.delete(
    "/{user_id}",
    response_model=AuthMessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete a user",
    description="Soft deletes a user profile from the database by marking them deleted. Admin privileges required.",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "User deleted successfully", "model": AuthMessageResponse},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — Admin privileges required"},
        404: {"description": "User not found"},
    },
)
async def delete_user(
    user_id: UUID,
    session: AsyncSession = Depends(get_db_session),
) -> AuthMessageResponse:
    result = await UserService.soft_delete_user(session, user_id)
    return AuthMessageResponse(message=result.get("message", "User deleted successfully"))


@router.put(
    "/{user_id}/status",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update user status",
    description="Updates a user's account status (e.g. active, suspended). Admin privileges required.",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "User status updated successfully", "model": UserProfileResponse},
        400: {"description": "Invalid status value"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — Admin privileges required"},
        404: {"description": "User not found"},
    },
)
async def update_status(
    user_id: UUID,
    payload: UpdateStatusRequest,
    session: AsyncSession = Depends(get_db_session),
) -> UserProfileResponse:
    return await UserService.update_status(session, user_id, payload)


@router.put(
    "/{user_id}/role",
    response_model=UserProfileResponse,
    status_code=status.HTTP_200_OK,
    summary="Update user role",
    description="Updates a user's role (e.g. Student, Parent, Teacher, Admin). Admin privileges required.",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "User role updated successfully", "model": UserProfileResponse},
        400: {"description": "Invalid role value"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — Admin privileges required"},
        404: {"description": "User not found"},
    },
)
async def update_role(
    user_id: UUID,
    payload: UpdateRoleRequest,
    session: AsyncSession = Depends(get_db_session),
) -> UserProfileResponse:
    return await UserService.update_role(session, user_id, payload)


@router.put(
    "/{user_id}/reset-password",
    response_model=AuthMessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Reset user password",
    description="Allows administrators to forcibly reset another user's password. Admin privileges required.",
    dependencies=[Depends(require_admin)],
    responses={
        200: {"description": "Password reset successfully", "model": AuthMessageResponse},
        400: {"description": "Weak password proposed"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — Admin privileges required"},
        404: {"description": "User not found"},
    },
)
async def reset_password(
    user_id: UUID,
    new_password: str = Form(..., min_length=8, description="The new password to set"),
    session: AsyncSession = Depends(get_db_session),
) -> AuthMessageResponse:
    result = await UserService.reset_password(session, user_id, new_password)
    return AuthMessageResponse(message=result.get("message", "Password reset successfully"))