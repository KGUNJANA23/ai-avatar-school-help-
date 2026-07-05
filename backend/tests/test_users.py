from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.deps import get_current_active_user
from app.api.v1.users.routes import router as users_router
from app.database.session import get_db_session
from app.models.enums import AccountStatus, UserRole
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import (
    PasswordChangeRequest,
    StatisticsResponse,
    UpdateProfileRequest,
    UpdateStatusRequest,
    UserListResponse,
    UserProfileResponse,
)
from app.services.users import UserService
from app.utils.security import hash_password


class FakeSession:
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False

    async def commit(self) -> None:
        self.committed = True

    async def refresh(self, obj) -> None:
        return None

    async def rollback(self) -> None:
        self.rolled_back = True


class FakeUploadFile:
    def __init__(self, *, filename: str = "avatar.png", content_type: str = "image/png", content: bytes = b"data") -> None:
        self.filename = filename
        self.content_type = content_type
        self._content = content

    async def read(self) -> bytes:
        return self._content


@pytest.fixture()
def user_instance() -> User:
    return User(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        password_hash=hash_password("Password1"),
        role=UserRole.STUDENT,
        phone_number="+15555550123",
        profile_picture=None,
        preferred_language="en",
        account_status=AccountStatus.ACTIVE,
        is_active=True,
        last_login=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        deleted_at=None,
    )


@pytest.fixture()
def admin_user_instance(user_instance: User) -> User:
    return User(
        id=uuid4(),
        full_name="Admin User",
        email="admin@example.com",
        password_hash=hash_password("Password1"),
        role=UserRole.ADMIN,
        phone_number="+15555550124",
        profile_picture=None,
        preferred_language="en",
        account_status=AccountStatus.ACTIVE,
        is_active=True,
        last_login=datetime.now(timezone.utc),
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
        deleted_at=None,
    )


def test_get_profile_serializes_user(user_instance: User) -> None:
    result = asyncio.run(UserService.get_profile(user_instance))

    assert isinstance(result, UserProfileResponse)
    assert result.email == user_instance.email
    assert result.account_status == AccountStatus.ACTIVE


def test_update_profile_rejects_duplicate_email(monkeypatch: pytest.MonkeyPatch, user_instance: User) -> None:
    async def email_exists(_session, _email):
        return True

    monkeypatch.setattr(UserRepository, "email_exists", email_exists)

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            UserService.update_profile(
                FakeSession(),
                user_instance,
                UpdateProfileRequest(email="other@example.com"),
            )
        )

    assert exc_info.value.status_code == 409


def test_update_profile_picture_requires_image(user_instance: User) -> None:
    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(UserService.update_profile_picture(FakeSession(), user_instance, FakeUploadFile(content_type="text/plain")))

    assert exc_info.value.status_code == 422


def test_update_profile_picture_saves_image(monkeypatch: pytest.MonkeyPatch, user_instance: User) -> None:
    captured = {}

    async def save_profile_picture(file, user_id):
        captured["filename"] = file.filename
        captured["user_id"] = user_id
        return f"uploads/profile_pictures/{user_id}.png"

    async def update_user(_session, _user_id, data):
        captured["data"] = data
        user_instance.profile_picture = data["profile_picture"]
        return user_instance

    monkeypatch.setattr("app.utils.files.save_profile_picture", save_profile_picture)
    monkeypatch.setattr(UserRepository, "update_user", update_user)

    result = asyncio.run(UserService.update_profile_picture(FakeSession(), user_instance, FakeUploadFile()))

    assert result.profile_picture == captured["data"]["profile_picture"]
    assert captured["filename"] == "avatar.png"
    assert captured["user_id"] == user_instance.id
    assert captured["data"]["profile_picture"].startswith("uploads/profile_pictures/")


def test_change_password_success(monkeypatch: pytest.MonkeyPatch, user_instance: User) -> None:
    captured = {}

    async def update_user(_session, _user_id, data):
        captured.update(data)
        return user_instance

    monkeypatch.setattr(UserRepository, "update_user", update_user)

    result = asyncio.run(
        UserService.change_password(
            FakeSession(),
            user_instance,
            PasswordChangeRequest(current_password="Password1", new_password="Password2", confirm_password="Password2"),
        )
    )

    assert result["message"] == "Password changed successfully"
    assert captured["password_hash"] != user_instance.password_hash


def test_list_users_paginates(monkeypatch: pytest.MonkeyPatch, user_instance: User) -> None:
    async def list_users(_session, **kwargs):
        assert kwargs["page"] == 2
        assert kwargs["page_size"] == 5
        return [user_instance], 6

    monkeypatch.setattr(UserRepository, "list_users", list_users)

    result = asyncio.run(UserService.list_users(FakeSession(), page=2, page_size=5))

    assert isinstance(result, UserListResponse)
    assert result.total == 6
    assert result.pages == 2
    assert result.items[0].email == user_instance.email


def test_update_status_marks_deleted(user_instance: User) -> None:
    captured = {}

    async def update_user(_session, _user_id, data):
        captured.update(data)
        user_instance.account_status = data["account_status"]
        user_instance.is_active = data["is_active"]
        user_instance.deleted_at = data["deleted_at"]
        return user_instance

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(UserRepository, "update_user", update_user)

    result = asyncio.run(
        UserService.update_status(
            FakeSession(),
            user_instance.id,
            UpdateStatusRequest(status=AccountStatus.DELETED),
        )
    )
    monkeypatch.undo()

    assert result.account_status == AccountStatus.DELETED
    assert captured["account_status"] == AccountStatus.DELETED
    assert captured["is_active"] is False
    assert captured["deleted_at"] is not None


def test_admin_routes_require_admin(monkeypatch: pytest.MonkeyPatch, user_instance: User, admin_user_instance: User) -> None:
    app = FastAPI()
    app.include_router(users_router, prefix="/api")

    async def get_db_session_override():
        yield FakeSession()

    app.dependency_overrides[get_db_session] = get_db_session_override

    async def get_user_override_student():
        return user_instance

    async def get_user_override_admin():
        return admin_user_instance

    app.dependency_overrides[get_current_active_user] = get_user_override_student

    async def list_users_stub(*_args, **_kwargs):
        return UserListResponse(items=[], total=0, page=1, page_size=20, pages=0)

    monkeypatch.setattr(UserService, "list_users", list_users_stub)

    client = TestClient(app)
    forbidden = client.get("/api/users")
    assert forbidden.status_code == 403

    app.dependency_overrides[get_current_active_user] = get_user_override_admin
    allowed = client.get("/api/users")
    assert allowed.status_code == 200
    assert allowed.json()["total"] == 0


def test_statistics_schema_round_trip() -> None:
    payload = StatisticsResponse(total_users=10, active_users=8, students=4, parents=2, teachers=2, admins=2)
    assert payload.total_users == 10
