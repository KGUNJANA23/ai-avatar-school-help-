from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.database.session import get_db_session
from app.schemas.auth import LoginRequest, LogoutRequest, RefreshTokenRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserResponse
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register_user(payload: RegisterRequest, session: AsyncSession = Depends(get_db_session)):
    await AuthService.register(session, payload)
    return {"message": "User registered successfully"}


@router.post("/login", response_model=TokenResponse)
async def login_user(payload: LoginRequest, session: AsyncSession = Depends(get_db_session)) -> TokenResponse:
    return await AuthService.login(session, payload)


@router.post("/logout")
async def logout_user(
    payload: LogoutRequest | None = None,
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
):
    refresh_token = payload.refresh_token if payload else None
    return await AuthService.logout(session, user_id=current_user.id, refresh_token=refresh_token)


@router.post("/refresh", response_model=TokenResponse)
async def refresh_tokens(payload: RefreshTokenRequest, session: AsyncSession = Depends(get_db_session)) -> TokenResponse:
    return await AuthService.refresh(session, payload)


@router.get("/me", response_model=UserResponse)
async def get_me(current_user=Depends(get_current_active_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)