from __future__ import annotations

import logging
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.database.session import get_db_session
from app.schemas.auth import (
    AuthMessageResponse,
    LoginRequest,
    LogoutRequest,
    RefreshTokenRequest,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse
from app.services.auth import AuthService

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=AuthMessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user",
    description="Registers a new user in the system with validation for email uniqueness, password strength, and role normalization.",
    responses={
        201: {"description": "User registered successfully", "model": AuthMessageResponse},
        400: {"description": "Validation error or email already registered"},
        500: {"description": "Internal database error"},
    },
)
async def register_user(
    payload: RegisterRequest,
    session: AsyncSession = Depends(get_db_session),
) -> AuthMessageResponse:
    try:
        logger.info(f"Initiating registration for user with email: {payload.email}")
        await AuthService.register(session, payload)
        logger.info(f"Successfully registered user with email: {payload.email}")
        return AuthMessageResponse(message="User registered successfully")
    except HTTPException as e:
        logger.warning(f"Registration validation failed for {payload.email}: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error during registration for {payload.email}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Registration failed: {str(e)}",
        )


@router.post(
    "/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Log in user",
    description="Authenticates user credentials and returns access and refresh tokens, as well as user profile information.",
    responses={
        200: {"description": "Authentication successful", "model": TokenResponse},
        401: {"description": "Invalid credentials or inactive account"},
        500: {"description": "Internal database error"},
    },
)
async def login_user(
    payload: LoginRequest,
    session: AsyncSession = Depends(get_db_session),
) -> TokenResponse:
    try:
        logger.info(f"Attempting login for user: {payload.email}")
        response = await AuthService.login(session, payload)
        logger.info(f"User login successful: {payload.email}")
        return response
    except HTTPException as e:
        logger.warning(f"Login failed for user {payload.email}: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error during login for {payload.email}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Login failed: {str(e)}",
        )


@router.post(
    "/logout",
    response_model=AuthMessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Log out user",
    description="Logs out the user. If a refresh token is supplied, revokes the refresh token. Otherwise, revokes all active refresh tokens for the user.",
    responses={
        200: {"description": "Logout successful", "model": AuthMessageResponse},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal database error"},
    },
)
async def logout_user(
    payload: LogoutRequest | None = None,
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> AuthMessageResponse:
    try:
        logger.info(f"Logging out user ID: {current_user.id}")
        refresh_token = payload.refresh_token if payload else None
        result = await AuthService.logout(session, user_id=current_user.id, refresh_token=refresh_token)
        logger.info(f"Successfully logged out user ID: {current_user.id}")
        return AuthMessageResponse(message=result.get("message", "Logged out successfully"))
    except HTTPException as e:
        logger.warning(f"Logout failed for user ID {current_user.id}: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error during logout for user ID {current_user.id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Logout failed: {str(e)}",
        )


@router.post(
    "/refresh",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="Refresh access tokens",
    description="Rotates a valid refresh token and issues a new pair of access and refresh tokens.",
    responses={
        200: {"description": "Token refresh successful", "model": TokenResponse},
        401: {"description": "Refresh token invalid, expired, or revoked"},
        500: {"description": "Internal database error"},
    },
)
async def refresh_tokens(
    payload: RefreshTokenRequest,
    session: AsyncSession = Depends(get_db_session),
) -> TokenResponse:
    try:
        logger.info("Requested token rotation/refresh flow")
        response = await AuthService.refresh(session, payload)
        logger.info("Successfully refreshed active access tokens")
        return response
    except HTTPException as e:
        logger.warning(f"Token refresh request failed: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error during token refresh: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Refresh failed: {str(e)}",
        )


@router.get(
    "/me",
    response_model=UserResponse,
    status_code=status.HTTP_200_OK,
    summary="Get current user details",
    description="Returns the profile information of the currently authenticated user.",
    responses={
        200: {"description": "Successfully retrieved user profile details", "model": UserResponse},
        401: {"description": "Not authenticated"},
        500: {"description": "Internal server error"},
    },
)
async def get_me(current_user=Depends(get_current_active_user)) -> UserResponse:
    try:
        logger.info(f"Fetching authenticated user details for ID: {current_user.id}")
        response = UserResponse.model_validate(current_user)
        logger.info(f"Profile fetched successfully for user ID: {current_user.id}")
        return response
    except Exception as e:
        logger.error(f"Failed to load profile for user ID {current_user.id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch profile: {str(e)}",
        )