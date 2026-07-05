from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from pydantic import Field

from app.models.enums import MemoryCategory, MemoryImportance
from app.schemas.common import SchemaBase


class MemoryCreate(SchemaBase):
    """Request schema for creating a memory."""
    
    user_id: UUID = Field(..., description="User ID")
    title: str = Field(..., min_length=1, max_length=255, description="Memory title")
    content: str = Field(..., min_length=1, description="Memory content")
    category: MemoryCategory = Field(..., description="Memory category")
    importance: MemoryImportance = Field(default=MemoryImportance.MEDIUM, description="Memory importance level")


class MemoryUpdate(SchemaBase):
    """Request schema for updating a memory."""
    
    title: Optional[str] = Field(None, min_length=1, max_length=255, description="Memory title")
    content: Optional[str] = Field(None, min_length=1, description="Memory content")
    category: Optional[MemoryCategory] = Field(None, description="Memory category")
    importance: Optional[MemoryImportance] = Field(None, description="Memory importance level")


class MemoryResponse(SchemaBase):
    """Response schema for a single memory."""
    
    id: str = Field(..., description="Memory ID")
    user_id: str = Field(..., description="User ID")
    title: str = Field(..., description="Memory title")
    content: str = Field(..., description="Memory content")
    category: str = Field(..., description="Memory category")
    importance: str = Field(..., description="Memory importance level")
    created_at: str = Field(..., description="ISO format timestamp")
    updated_at: str = Field(..., description="ISO format timestamp")


class MemoryListResponse(SchemaBase):
    """Response schema for paginated memory list."""
    
    total_memories: int = Field(..., description="Total number of memories")
    current_page: int = Field(..., description="Current page number")
    total_pages: int = Field(..., description="Total number of pages")
    memories: List[MemoryResponse] = Field(..., description="List of memories")


class DeleteMemoriesResponse(SchemaBase):
    """Response schema for delete memories operation."""
    
    deleted_count: int = Field(..., description="Number of memories deleted")


class UserContextResponse(SchemaBase):
    """Response schema for user context."""
    
    context: str = Field(..., description="Formatted context string for LLM")
