from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi import Depends, FastAPI, HTTPException
from fastapi.testclient import TestClient
from jose import ExpiredSignatureError

from app.api.deps import get_current_active_user, require_admin
from app.api.v1.auth.routes import router as auth_router
from app.models.enums import AccountStatus
from app.models.enums import UserRole
from app.models.user import User
from app.repositories.refresh_token import RefreshTokenRepository
from app.repositories.user import UserRepository
from app.schemas.auth import LoginRequest, RegisterRequest
from app.services.auth import AuthService
from app.utils import security


class FakeSession:
    def __init__(self) -> None:
        self.committed = False
        self.rolled_back = False

    async def commit(self) -> None:
        self.committed = True

    async def refresh(self, obj) -> None:
        return None

    async def execute(self, statement):
        return None

    async def flush(self) -> None:
        return None

    async def rollback(self) -> None:
        self.rolled_back = True


@pytest.fixture()
def user_instance() -> User:
    return User(
        id=uuid4(),
        full_name="Test User",
        email="test@example.com",
        password_hash=security.hash_password("Password1"),
        role=UserRole.STUDENT,
        account_status=AccountStatus.ACTIVE,
        is_active=True,
        deleted_at=None,
        created_at=datetime.now(timezone.utc),
        updated_at=datetime.now(timezone.utc),
    )


@pytest.mark.parametrize(
    "password,expected",
    [("Password1", True), ("wrong-password", False)],
)
def test_password_hashing_roundtrip(password: str, expected: bool) -> None:
    hashed = security.hash_password("Password1")
    assert security.verify_password(password, hashed) is expected


@pytest.mark.parametrize("role_value", ["Student", "parent", "Teacher", "School Admin"])
def test_register_role_normalization(role_value: str) -> None:
    payload = RegisterRequest(
        full_name="Test User",
        email="test@example.com",
        password="Password1",
        confirm_password="Password1",
        role=role_value,
    )
    assert payload.role in {UserRole.STUDENT, UserRole.PARENT, UserRole.TEACHER, UserRole.ADMIN}


def test_register_success(monkeypatch: pytest.MonkeyPatch, user_instance: User) -> None:
    session = FakeSession()
    captured = {}

    async def email_exists(_session, _email):
        return False

    async def create_user(_session, data):
        captured.update(data)
        return user_instance

    monkeypatch.setattr(UserRepository, "email_exists", email_exists)
    monkeypatch.setattr(UserRepository, "create_user", create_user)

    payload = RegisterRequest(
        full_name="Test User",
        email="TEST@example.com",
        password="Password1",
        confirm_password="Password1",
        role="Student",
    )

    result = asyncio.run(AuthService.register(session, payload))

    assert result.email == "test@example.com"
    assert captured["password_hash"] != "Password1"
    assert captured["role"] == UserRole.STUDENT
    assert session.committed is True


def test_duplicate_registration(monkeypatch: pytest.MonkeyPatch) -> None:
    async def email_exists(_session, _email):
        return True

    monkeypatch.setattr(UserRepository, "email_exists", email_exists)

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(
            AuthService.register(
                FakeSession(),
                RegisterRequest(
                    full_name="Test User",
                    email="test@example.com",
                    password="Password1",
                    confirm_password="Password1",
                    role="Student",
                ),
            )
        )

    assert exc_info.value.status_code == 409


def test_login_success(monkeypatch: pytest.MonkeyPatch, user_instance: User) -> None:
    session = FakeSession()
    captured = {}

    async def get_by_email(_session, _email):
        return user_instance

    async def create_refresh(_session, data):
        captured.update(data)
        return None

    monkeypatch.setattr(UserRepository, "get_by_email", get_by_email)
    monkeypatch.setattr(RefreshTokenRepository, "create", create_refresh)

    result = asyncio.run(AuthService.login(session, LoginRequest(email="test@example.com", password="Password1")))

    assert result.access_token
    assert result.refresh_token
    assert result.user.email == "test@example.com"
    assert captured["token_hash"]


def test_invalid_login(monkeypatch: pytest.MonkeyPatch, user_instance: User) -> None:
    async def get_by_email(_session, _email):
        return user_instance

    monkeypatch.setattr(UserRepository, "get_by_email", get_by_email)

    with pytest.raises(HTTPException) as exc_info:
        asyncio.run(AuthService.login(FakeSession(), LoginRequest(email="test@example.com", password="WrongPass1")))

    assert exc_info.value.status_code == 401


def test_expired_jwt_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    def raise_expired(_token: str):
        raise ExpiredSignatureError("expired")

    monkeypatch.setattr("app.services.auth.decode_token", raise_expired)

    with pytest.raises(HTTPException) as exc_info:
        AuthService.verify_access_token("expired.token.value")

    assert exc_info.value.status_code == 401


def test_protected_endpoint_access(monkeypatch: pytest.MonkeyPatch, user_instance: User) -> None:
    app = FastAPI()
    app.include_router(auth_router, prefix="/api")

    async def get_db_session_override():
        yield FakeSession()

    async def get_by_id(_session, _user_id):
        return user_instance

    monkeypatch.setattr(UserRepository, "get_by_id", get_by_id)
    monkeypatch.setattr(AuthService, "verify_access_token", lambda _token: {"sub": str(user_instance.id), "type": "access"})

    from app.database.session import get_db_session

    app.dependency_overrides[get_db_session] = get_db_session_override

    @app.get("/protected")
    async def protected(current_user=Depends(get_current_active_user)):
        return {"user_id": str(current_user.id)}

    client = TestClient(app)
    response = client.get("/protected", headers={"Authorization": "Bearer valid-token"})

    assert response.status_code == 200
    assert response.json()["user_id"] == str(user_instance.id)


def test_role_based_authorization(monkeypatch: pytest.MonkeyPatch, user_instance: User) -> None:
    app = FastAPI()

    async def get_db_session_override():
        yield FakeSession()

    from app.database.session import get_db_session

    app.dependency_overrides[get_db_session] = get_db_session_override
    monkeypatch.setattr(AuthService, "verify_access_token", lambda _token: {"sub": str(user_instance.id), "type": "access"})

    async def get_by_id(_session, _user_id):
        return user_instance

    monkeypatch.setattr(UserRepository, "get_by_id", get_by_id)

    @app.get("/admin-only")
    async def admin_only(current_user=Depends(require_admin)):
        return {"role": current_user.role.value}

    client = TestClient(app)
    forbidden_response = client.get("/admin-only", headers={"Authorization": "Bearer valid-token"})
    assert forbidden_response.status_code == 403

    user_instance.role = UserRole.ADMIN
    allowed_response = client.get("/admin-only", headers={"Authorization": "Bearer valid-token"})
    assert allowed_response.status_code == 200
    assert allowed_response.json()["role"] == "admin"
