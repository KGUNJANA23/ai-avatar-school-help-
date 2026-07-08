from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from pydantic import Field, field_validator

from app.schemas.common import SchemaBase


class ChatRequest(SchemaBase):
    """Request schema for chat endpoint."""
    
    user_id: UUID = Field(..., description="User ID")
    message: str = Field(..., min_length=1, description="User message")
    language: Optional[str] = Field(None, description="Active user language locale")
    avatar: Optional[str] = Field("aria", description="Active selected avatar variant")
    tone: Optional[dict] = Field(None, description="Tone settings from Prompt Studio")
    customPrompt: Optional[str] = Field(None, description="Custom system prompt from Prompt Studio")
    session_id: UUID | None = Field(None, description="Optional session ID")
    language: str | None = Field(None, description="Optional language locale preference (e.g. en-US)")
    
    @field_validator("message")
    @classmethod
    def message_not_empty(cls, v: str) -> str:
        """Validate that message is not empty or just whitespace."""
        if not v or not v.strip():
            raise ValueError("Message cannot be empty")
        return v.strip()


class ChatResponse(SchemaBase):
    """Response schema for chat endpoint."""
    
    response: str = Field(..., description="AI response")
    conversation_id: str = Field(..., description="Conversation ID")
    timestamp: str = Field(..., description="ISO format timestamp")


class ConversationResponse(SchemaBase):
    """Response schema for a single conversation."""
    
    conversation_id: str = Field(..., description="Conversation ID")
    user_message: str = Field(..., description="User's message")
    ai_response: str = Field(..., description="AI's response")
    timestamp: str = Field(..., description="ISO format timestamp")


class ConversationHistoryResponse(SchemaBase):
    """Response schema for conversation history with pagination."""
    
    total_conversations: int = Field(..., description="Total number of conversations")
    current_page: int = Field(..., description="Current page number")
    total_pages: int = Field(..., description="Total number of pages")
    conversations: List[ConversationResponse] = Field(..., description="List of conversations")


class DeleteHistoryResponse(SchemaBase):
    """Response schema for delete history operation."""
    
    deleted_count: int = Field(..., description="Number of conversations deleted")
