from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import EmailStr, Field, field_validator, model_validator

from app.models.enums import AccountStatus, UserRole
from app.schemas.common import SchemaBase


class UserCreate(SchemaBase):
    full_name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password_hash: str = Field(min_length=1, max_length=255)
    role: UserRole = UserRole.STUDENT
    phone_number: str | None = Field(default=None, max_length=32)
    profile_picture: str | None = Field(default=None, max_length=1024)
    preferred_language: str | None = Field(default="en", max_length=32)
    is_active: bool = True


class UserUpdate(SchemaBase):
    full_name: str | None = Field(default=None, max_length=255)
    email: EmailStr | None = None
    password_hash: str | None = Field(default=None, max_length=255)
    role: UserRole | None = None
    phone_number: str | None = Field(default=None, max_length=32)
    profile_picture: str | None = Field(default=None, max_length=1024)
    preferred_language: str | None = Field(default=None, max_length=32)
    is_active: bool | None = None


class UpdateProfileRequest(SchemaBase):
    full_name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = None
    phone_number: str | None = Field(default=None, max_length=32)
    profile_picture: str | None = Field(default=None, max_length=1024)
    preferred_language: str | None = Field(default=None, max_length=32)


class PasswordChangeRequest(SchemaBase):
    current_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("Password must be at least 8 characters long")
        requirements = [
            any(char.islower() for char in value),
            any(char.isupper() for char in value),
            any(char.isdigit() for char in value),
        ]
        if not all(requirements):
            raise ValueError("Password must contain uppercase, lowercase, and numeric characters")
        return value

    @model_validator(mode="after")
    def validate_confirmation(self):
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self


class UpdateRoleRequest(SchemaBase):
    role: UserRole


class UpdateStatusRequest(SchemaBase):
    status: AccountStatus


class UserProfileResponse(SchemaBase):
    id: UUID
    full_name: str
    email: EmailStr
    role: UserRole
    phone_number: str | None
    profile_picture: str | None
    preferred_language: str | None
    account_status: AccountStatus
    is_active: bool
    last_login: datetime | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None


class UserResponse(SchemaBase):
    id: UUID
    full_name: str
    email: EmailStr
    role: UserRole
    phone_number: str | None
    profile_picture: str | None
    preferred_language: str | None
    account_status: AccountStatus
    is_active: bool
    last_login: datetime | None
    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None


class UserListResponse(SchemaBase):
    items: list[UserProfileResponse]
    total: int
    page: int
    page_size: int
    pages: int


class StatisticsResponse(SchemaBase):
    total_users: int
    active_users: int
    students: int
    parents: int
    teachers: int
    admins: int
