from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from jose import ExpiredSignatureError, JWTError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.enums import AccountStatus, UserRole
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, RefreshTokenRequest, RegisterRequest, TokenResponse
from app.schemas.user import UserResponse
from app.utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    get_token_jti,
    get_token_subject,
    hash_password,
    hash_token,
    verify_password,
)


class AuthService:
    @staticmethod
    async def register(session: AsyncSession, payload: RegisterRequest):
        email = payload.email.lower()
        if await UserRepository.email_exists(session, email):
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
        user = await UserRepository.create_user(
            session,
            {
                "full_name": payload.full_name,
                "email": email,
                "password_hash": hash_password(payload.password),
                "role": payload.role,
                "is_active": True,
            },
        )
        await session.commit()
        await session.refresh(user)
        return user

    @staticmethod
    async def login(session: AsyncSession, payload: LoginRequest) -> TokenResponse:
        user = await UserRepository.get_by_email(session, payload.email.lower())
        if user is None or not verify_password(payload.password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
        if user.deleted_at is not None or user.account_status != AccountStatus.ACTIVE or not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive")

        await UserRepository.set_last_login(session, user.id)
        await session.commit()

        return await AuthService._issue_tokens(session, user)

    @staticmethod
    async def refresh(session: AsyncSession, payload: RefreshTokenRequest) -> TokenResponse:
        token_data = AuthService._decode_refresh_token(payload.refresh_token)
        try:
            jti = get_token_jti(token_data)
            subject = get_token_subject(token_data)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token claims") from exc
        user = await AuthService._get_active_user_by_subject(session, subject)

        token_record = await RefreshTokenRepository.get_valid_by_jti(session, jti)
        if token_record is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is invalid or revoked")
        if token_record.token_hash != hash_token(payload.refresh_token):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is invalid or revoked")

        await RefreshTokenRepository.revoke_by_jti(session, jti, reason="rotated")
        await session.commit()
        return await AuthService._issue_tokens(session, user)

    @staticmethod
    async def logout(session: AsyncSession, *, user_id: UUID | None = None, refresh_token: str | None = None) -> dict[str, str]:
        if refresh_token:
            try:
                token_data = AuthService._decode_refresh_token(refresh_token)
                jti = get_token_jti(token_data)
            except (HTTPException, ValueError) as exc:
                await session.rollback()
                if isinstance(exc, ValueError):
                    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token claims") from exc
                raise
            await RefreshTokenRepository.revoke_by_jti(session, jti, reason="logout")
        elif user_id is not None:
            await RefreshTokenRepository.revoke_all_for_user(session, user_id, reason="logout")

        await session.commit()
        return {"message": "Logged out successfully"}

    @staticmethod
    def verify_access_token(token: str) -> dict[str, str | int]:
        token_data = AuthService._decode_token(token)
        token_type = token_data.get("type")
        if token_type != "access":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid access token")
        return token_data

    @staticmethod
    def verify_refresh_token(token: str) -> dict[str, str | int]:
        token_data = AuthService._decode_refresh_token(token)
        if token_data.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
        return token_data

    @staticmethod
    async def build_token_response(session: AsyncSession, user) -> TokenResponse:
        return await AuthService._issue_tokens(session, user)

    @staticmethod
    async def _issue_tokens(session: AsyncSession, user) -> TokenResponse:
        access_token, access_expires_at = create_access_token(str(user.id), {"role": user.role.value})
        refresh_token, refresh_expires_at = create_refresh_token(str(user.id), {"role": user.role.value})
        refresh_token_data = AuthService.verify_refresh_token(refresh_token)
        await RefreshTokenRepository.create(
            session,
            {
                "user_id": user.id,
                "token_hash": hash_token(refresh_token),
                "jti": get_token_jti(refresh_token_data),
                "expires_at": refresh_expires_at,
                "revoked_at": None,
                "revoked_reason": None,
            },
        )
        await session.commit()
        await session.refresh(user)
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=UserResponse.model_validate(user),
            access_token_expires_at=access_expires_at,
            refresh_token_expires_at=refresh_expires_at,
        )

    @staticmethod
    async def _get_active_user_by_subject(session: AsyncSession, subject: str):
        try:
            user_id = UUID(subject)
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject") from exc

        user = await UserRepository.get_by_id(session, user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
        if user.deleted_at is not None or user.account_status != AccountStatus.ACTIVE or not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive")
        return user

    @staticmethod
    def _decode_token(token: str) -> dict[str, str | int]:
        try:
            return decode_token(token)
        except ExpiredSignatureError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired") from exc
        except JWTError as exc:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token") from exc

    @staticmethod
    def _decode_refresh_token(token: str) -> dict[str, str | int]:
        token_data = AuthService._decode_token(token)
        if token_data.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")
        return token_data