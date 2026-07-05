from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field, field_validator

from app.models.enums import UserRole
from app.schemas.common import SchemaBase
from app.schemas.user import UserResponse


class RegisterRequest(SchemaBase):
    full_name: str = Field(min_length=2, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)
    role: UserRole = UserRole.STUDENT

    @field_validator("role", mode="before")
    @classmethod
    def normalize_role(cls, value):
        if isinstance(value, UserRole):
            return value
        normalized = str(value).strip().lower().replace(" ", "_")
        if normalized in {"school_admin", "schooladmin"}:
            normalized = "admin"
        role_aliases = {
            "student": UserRole.STUDENT,
            "parent": UserRole.PARENT,
            "teacher": UserRole.TEACHER,
            "admin": UserRole.ADMIN,
        }
        if normalized not in role_aliases:
            raise ValueError("Invalid role")
        return role_aliases[normalized]

    @field_validator("password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters long")
        requirements = [any(char.islower() for char in value), any(char.isupper() for char in value), any(char.isdigit() for char in value)]
        if not all(requirements):
            raise ValueError("Password must contain uppercase, lowercase, and numeric characters")
        return value

    @field_validator("confirm_password")
    @classmethod
    def confirm_password_strength(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Confirm password must be at least 8 characters long")
        return value

    @field_validator("confirm_password")
    @classmethod
    def confirm_password_matches(cls, value: str, info):
        password = info.data.get("password")
        if password and value != password:
            raise ValueError("Passwords do not match")
        return value


class LoginRequest(SchemaBase):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenRequest(SchemaBase):
    refresh_token: str = Field(min_length=1)


class TokenResponse(SchemaBase):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserResponse
    access_token_expires_at: datetime
    refresh_token_expires_at: datetime


class LogoutRequest(SchemaBase):
    refresh_token: str | None = None


class AuthMessageResponse(SchemaBase):
    message: str
    user_id: UUID | None = None
