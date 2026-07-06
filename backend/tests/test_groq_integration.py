"""Tests for the Groq provider integration and the /chat process_chat flow.

Async tests use asyncio.run() to match the project convention (no pytest-asyncio installed).
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from app.ai.providers.groq_provider import GroqProvider
from app.ai.providers.base_provider import AIResponse
from app.schemas.chat import ChatRequest


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_ai_response(text: str = "Hello from Groq!") -> AIResponse:
    return AIResponse(
        response=text,
        provider="groq",
        tokens_used=42,
        response_time=0.5,
        model="llama-3.1-8b-instant",
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


class FakeSession:
    """Minimal async session stub that tracks calls made by process_chat."""

    def __init__(self) -> None:
        self.added: list = []
        self.committed = 0
        self.flushed = 0
        self.rolled_back = 0

    def add(self, obj) -> None:
        self.added.append(obj)

    async def commit(self) -> None:
        self.committed += 1

    async def flush(self) -> None:
        self.flushed += 1

    async def refresh(self, obj) -> None:
        if not getattr(obj, "timestamp", None):
            obj.timestamp = datetime.now(timezone.utc)
        if not getattr(obj, "id", None):
            obj.id = uuid4()

    async def rollback(self) -> None:
        self.rolled_back += 1

    async def execute(self, stmt):
        return MagicMock(scalar_one_or_none=lambda: None)


# ---------------------------------------------------------------------------
# Bug 3 — _build_messages splits SYSTEM / USER MESSAGE correctly
# ---------------------------------------------------------------------------

class TestGroqBuildMessages:
    def test_splits_system_and_user_sections(self):
        prompt = (
            "SYSTEM:\nYou are a helpful assistant.\n"
            "\nUSER CONTEXT:\nSome context.\n"
            "\nUSER MESSAGE:\nWhat is 2+2?"
        )
        messages = GroqProvider._build_messages(prompt)
        assert len(messages) == 2
        assert messages[0]["role"] == "system"
        assert "helpful assistant" in messages[0]["content"]
        assert messages[1]["role"] == "user"
        assert "2+2" in messages[1]["content"]

    def test_no_system_marker_returns_single_user_message(self):
        prompt = "Just a plain user message."
        messages = GroqProvider._build_messages(prompt)
        assert len(messages) == 1
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == prompt

    def test_system_without_user_message_marker(self):
        prompt = "SYSTEM:\nSystem instructions only."
        messages = GroqProvider._build_messages(prompt)
        assert any(m["role"] == "system" for m in messages)
        assert any(m["role"] == "user" for m in messages)

    def test_user_content_is_not_empty_when_user_message_present(self):
        prompt = "SYSTEM:\nBe helpful.\n\nUSER MESSAGE:\nTell me a joke."
        messages = GroqProvider._build_messages(prompt)
        user_msg = next(m for m in messages if m["role"] == "user")
        assert user_msg["content"].strip() != ""


# ---------------------------------------------------------------------------
# Bug 3 — generate_response sends _build_messages output to Groq
# ---------------------------------------------------------------------------

def test_groq_calls_with_system_and_user_messages():
    """generate_response must pass both system and user role messages to Groq."""

    async def _run():
        provider = GroqProvider(api_key="test-key", model="llama-3.1-8b-instant")

        mock_choice = MagicMock()
        mock_choice.message.content = "Groq reply"
        mock_usage = MagicMock()
        mock_usage.total_tokens = 10
        mock_completion = MagicMock()
        mock_completion.choices = [mock_choice]
        mock_completion.usage = mock_usage

        mock_client = AsyncMock()
        mock_client.chat.completions.create = AsyncMock(return_value=mock_completion)
        provider._client = mock_client

        prompt = "SYSTEM:\nBe concise.\n\nUSER MESSAGE:\nHello!"
        result = await provider.generate_response(prompt=prompt)

        call_kwargs = mock_client.chat.completions.create.call_args.kwargs
        messages_sent = call_kwargs["messages"]
        roles = [m["role"] for m in messages_sent]

        assert "system" in roles, "Expected a system role message sent to Groq"
        assert "user" in roles, "Expected a user role message sent to Groq"
        assert result.response == "Groq reply"
        assert result.provider == "groq"

    asyncio.run(_run())


# ---------------------------------------------------------------------------
# Bug 1 & 2 — process_chat owns single commit + rolls back on failure
#
# get_ai_engine is lazily imported inside process_chat so we must patch
# the source at app.ai.provider.get_ai_engine, not chat_service.get_ai_engine.
# ---------------------------------------------------------------------------

def test_process_chat_single_commit_on_success():
    """Both conversation and metadata flushed then committed exactly once."""

    async def _run():
        from app.services.chat_service import process_chat

        db = FakeSession()
        request = ChatRequest(user_id=uuid4(), message="Hello!")
        mock_ai = _make_ai_response()

        async def fake_store_conversation(**kwargs):
            conv = MagicMock()
            conv.id = uuid4()
            conv.timestamp = datetime.now(timezone.utc)
            return conv

        async def fake_store_metadata(**kwargs):
            return MagicMock()

        with patch("app.ai.provider.get_ai_engine") as mock_factory:
            engine = AsyncMock()
            engine.generate_response = AsyncMock(return_value=(mock_ai, "prompt"))
            mock_factory.return_value = engine

            with patch("app.services.chat_service.store_conversation", side_effect=fake_store_conversation), \
                 patch("app.services.chat_service.store_ai_metadata", side_effect=fake_store_metadata):
                response = await process_chat(db, request)

        assert db.committed == 1, f"Expected 1 commit, got {db.committed}"
        assert db.rolled_back == 0
        assert response.response == mock_ai.response

    asyncio.run(_run())


def test_process_chat_rollback_on_db_failure():
    """DatabaseError from store_conversation must trigger rollback, but return AI response anyway."""

    async def _run():
        from app.services.chat_service import process_chat, DatabaseError

        db = FakeSession()
        request = ChatRequest(user_id=uuid4(), message="Trigger DB failure")
        mock_ai = _make_ai_response()

        async def failing_store(**kwargs):
            raise DatabaseError("DB write failed")

        with patch("app.ai.provider.get_ai_engine") as mock_factory:
            engine = AsyncMock()
            engine.generate_response = AsyncMock(return_value=(mock_ai, "prompt"))
            mock_factory.return_value = engine

            with patch("app.services.chat_service.store_conversation", side_effect=failing_store):
                response = await process_chat(db, request)
                assert response.response == mock_ai.response

        assert db.rolled_back >= 1, "Expected rollback on DB failure"
        assert db.committed == 0

    asyncio.run(_run())


def test_process_chat_raises_on_empty_message():
    """Whitespace-only message must raise ValueError before any AI/DB call."""

    async def _run():
        from app.services.chat_service import process_chat

        db = FakeSession()
        request = object.__new__(ChatRequest)
        object.__setattr__(request, "user_id", uuid4())
        object.__setattr__(request, "message", "   ")

        with pytest.raises(ValueError, match="[Ee]mpty|empty"):
            await process_chat(db, request)

        assert db.committed == 0
        assert db.rolled_back == 0

    asyncio.run(_run())


def test_process_chat_rollback_on_ai_service_error():
    """AIServiceError from the engine must also trigger rollback, no commit."""

    async def _run():
        from app.services.chat_service import process_chat, AIServiceError

        db = FakeSession()
        request = ChatRequest(user_id=uuid4(), message="Hello AI")

        with patch("app.ai.provider.get_ai_engine") as mock_factory:
            engine = AsyncMock()
            engine.generate_response = AsyncMock(side_effect=AIServiceError("Groq down"))
            mock_factory.return_value = engine

            with pytest.raises(AIServiceError):
                await process_chat(db, request)

        assert db.rolled_back >= 1, "Expected rollback on AIServiceError"
        assert db.committed == 0

    asyncio.run(_run())
