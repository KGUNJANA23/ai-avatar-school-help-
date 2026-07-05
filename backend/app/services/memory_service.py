from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import List, Optional, Tuple
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete, and_, or_
from sqlalchemy.orm import selectinload

from app.models.conversation import Conversation
from app.models.memory import Memory
from app.models.user import User
from app.models.enums import MemoryCategory, MemoryImportance
from app.schemas.memory import (
    MemoryCreate,
    MemoryUpdate,
    MemoryResponse,
    MemoryListResponse,
    DeleteMemoriesResponse,
    UserContextResponse,
)

logger = logging.getLogger(__name__)


class DatabaseError(Exception):
    """Exception raised when database operation fails."""
    pass


class NotFoundError(Exception):
    """Exception raised when a resource is not found."""
    pass


class ValidationError(Exception):
    """Exception raised when validation fails."""
    pass


def validate_pagination_params(page: int, limit: int) -> Tuple[int, int]:
    """
    Validate and normalize pagination parameters.
    
    Args:
        page: Page number (1-indexed)
        limit: Number of items per page
        
    Returns:
        Tuple of validated (page, limit)
        
    Raises:
        ValidationError: If parameters are invalid
    """
    DEFAULT_LIMIT = 20
    MAX_LIMIT = 100
    
    if page < 1:
        raise ValidationError("Page number must be >= 1")
    
    if limit < 1:
        raise ValidationError("Limit must be >= 1")
    
    if limit > MAX_LIMIT:
        logger.warning(f"Limit {limit} exceeds maximum {MAX_LIMIT}, using maximum")
        limit = MAX_LIMIT
    
    return page, limit


def calculate_pagination_offset(page: int, limit: int) -> int:
    """
    Calculate database offset for pagination.
    
    Args:
        page: Page number (1-indexed)
        limit: Number of items per page
        
    Returns:
        Offset value for database query
    """
    return (page - 1) * limit


def calculate_total_pages(total_items: int, limit: int) -> int:
    """
    Calculate total number of pages.
    
    Args:
        total_items: Total number of items
        limit: Items per page
        
    Returns:
        Total number of pages
    """
    return (total_items + limit - 1) // limit if total_items > 0 else 0


async def create_memory(
    session: AsyncSession,
    request: MemoryCreate,
) -> MemoryResponse:
    """
    Create a new memory for a user.
    
    Args:
        session: Database session
        request: Memory creation request
        
    Returns:
        MemoryResponse with created memory details
        
    Raises:
        NotFoundError: If user doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Creating memory for user {request.user_id}")
        
        # Check if user exists
        user_result = await session.execute(select(User).where(User.id == request.user_id))
        user = user_result.scalar_one_or_none()
        if user is None:
            logger.warning(f"User {request.user_id} not found")
            raise NotFoundError(f"User {request.user_id} not found")
        
        # Create memory
        memory = Memory(
            id=uuid4(),
            user_id=request.user_id,
            title=request.title,
            content=request.content,
            category=request.category,
            importance=request.importance,
        )
        
        session.add(memory)
        await session.commit()
        await session.refresh(memory)
        
        logger.info(f"Memory {memory.id} created successfully for user {request.user_id}")
        
        return MemoryResponse(
            id=str(memory.id),
            user_id=str(memory.user_id),
            title=memory.title,
            content=memory.content,
            category=memory.category.value,
            importance=memory.importance.value,
            created_at=memory.created_at.isoformat(),
            updated_at=memory.updated_at.isoformat(),
        )
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to create memory: {str(e)}")
        await session.rollback()
        raise DatabaseError(f"Failed to create memory: {str(e)}")


async def get_user_memories(
    session: AsyncSession,
    user_id: UUID,
    page: int = 1,
    limit: int = 20,
    category: Optional[MemoryCategory] = None,
    importance: Optional[MemoryImportance] = None,
) -> MemoryListResponse:
    """
    Get memories for a user with pagination and filtering.
    
    Args:
        session: Database session
        user_id: User ID
        page: Page number (1-indexed, default 1)
        limit: Items per page (default 20, max 100)
        category: Optional category filter
        importance: Optional importance filter
        
    Returns:
        MemoryListResponse with paginated memories
        
    Raises:
        ValidationError: If pagination parameters are invalid
        NotFoundError: If user doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Fetching memories for user {user_id}, page {page}, limit {limit}")
        
        # Validate pagination parameters
        page, limit = validate_pagination_params(page, limit)
        
        # Check if user exists
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if user is None:
            logger.warning(f"User {user_id} not found")
            raise NotFoundError(f"User {user_id} not found")
        
        # Build query with filters
        conditions = [Memory.user_id == user_id]
        if category:
            conditions.append(Memory.category == category)
        if importance:
            conditions.append(Memory.importance == importance)
        
        # Get total count
        count_query = select(func.count()).select_from(Memory).where(and_(*conditions))
        total_result = await session.execute(count_query)
        total_memories = total_result.scalar() or 0
        
        # Calculate pagination
        offset = calculate_pagination_offset(page, limit)
        total_pages = calculate_total_pages(total_memories, limit)
        
        # Get memories (newest first)
        query = (
            select(Memory)
            .where(and_(*conditions))
            .order_by(Memory.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await session.execute(query)
        memories = result.scalars().all()
        
        # Convert to response format
        memory_responses = [
            MemoryResponse(
                id=str(mem.id),
                user_id=str(mem.user_id),
                title=mem.title,
                content=mem.content,
                category=mem.category.value,
                importance=mem.importance.value,
                created_at=mem.created_at.isoformat(),
                updated_at=mem.updated_at.isoformat(),
            )
            for mem in memories
        ]
        
        logger.info(f"Retrieved {len(memory_responses)} memories for user {user_id}")
        
        return MemoryListResponse(
            total_memories=total_memories,
            current_page=page,
            total_pages=total_pages,
            memories=memory_responses,
        )
        
    except (ValidationError, NotFoundError) as e:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch memories: {str(e)}")
        raise DatabaseError(f"Failed to fetch memories: {str(e)}")


async def get_memory_by_id(
    session: AsyncSession,
    memory_id: UUID,
) -> MemoryResponse:
    """
    Get a single memory by ID.
    
    Args:
        session: Database session
        memory_id: Memory ID
        
    Returns:
        MemoryResponse with memory details
        
    Raises:
        NotFoundError: If memory doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Fetching memory {memory_id}")
        
        query = select(Memory).where(Memory.id == memory_id)
        result = await session.execute(query)
        memory = result.scalar_one_or_none()
        
        if memory is None:
            logger.warning(f"Memory {memory_id} not found")
            raise NotFoundError(f"Memory {memory_id} not found")
        
        logger.info(f"Memory {memory_id} found")
        
        return MemoryResponse(
            id=str(memory.id),
            user_id=str(memory.user_id),
            title=memory.title,
            content=memory.content,
            category=memory.category.value,
            importance=memory.importance.value,
            created_at=memory.created_at.isoformat(),
            updated_at=memory.updated_at.isoformat(),
        )
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch memory: {str(e)}")
        raise DatabaseError(f"Failed to fetch memory: {str(e)}")


async def update_memory(
    session: AsyncSession,
    memory_id: UUID,
    request: MemoryUpdate,
) -> MemoryResponse:
    """
    Update an existing memory.
    
    Args:
        session: Database session
        memory_id: Memory ID
        request: Memory update request
        
    Returns:
        MemoryResponse with updated memory details
        
    Raises:
        NotFoundError: If memory doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Updating memory {memory_id}")
        
        # Get memory
        query = select(Memory).where(Memory.id == memory_id)
        result = await session.execute(query)
        memory = result.scalar_one_or_none()
        
        if memory is None:
            logger.warning(f"Memory {memory_id} not found")
            raise NotFoundError(f"Memory {memory_id} not found")
        
        # Update fields if provided
        if request.title is not None:
            memory.title = request.title
        if request.content is not None:
            memory.content = request.content
        if request.category is not None:
            memory.category = request.category
        if request.importance is not None:
            memory.importance = request.importance
        
        memory.updated_at = datetime.now(timezone.utc)
        
        await session.commit()
        await session.refresh(memory)
        
        logger.info(f"Memory {memory_id} updated successfully")
        
        return MemoryResponse(
            id=str(memory.id),
            user_id=str(memory.user_id),
            title=memory.title,
            content=memory.content,
            category=memory.category.value,
            importance=memory.importance.value,
            created_at=memory.created_at.isoformat(),
            updated_at=memory.updated_at.isoformat(),
        )
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to update memory: {str(e)}")
        await session.rollback()
        raise DatabaseError(f"Failed to update memory: {str(e)}")


async def delete_memory(
    session: AsyncSession,
    memory_id: UUID,
) -> None:
    """
    Delete a single memory by ID.
    
    Args:
        session: Database session
        memory_id: Memory ID
        
    Raises:
        NotFoundError: If memory doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Deleting memory {memory_id}")
        
        # Check if memory exists
        query = select(Memory).where(Memory.id == memory_id)
        result = await session.execute(query)
        memory = result.scalar_one_or_none()
        
        if memory is None:
            logger.warning(f"Memory {memory_id} not found")
            raise NotFoundError(f"Memory {memory_id} not found")
        
        # Delete memory
        delete_query = delete(Memory).where(Memory.id == memory_id)
        await session.execute(delete_query)
        await session.commit()
        
        logger.info(f"Memory {memory_id} deleted successfully")
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to delete memory: {str(e)}")
        await session.rollback()
        raise DatabaseError(f"Failed to delete memory: {str(e)}")


async def delete_user_memories(
    session: AsyncSession,
    user_id: UUID,
) -> DeleteMemoriesResponse:
    """
    Delete all memories for a user.
    
    Args:
        session: Database session
        user_id: User ID
        
    Returns:
        DeleteMemoriesResponse with number of deleted memories
        
    Raises:
        NotFoundError: If user doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Deleting all memories for user {user_id}")
        
        # Check if user exists
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if user is None:
            logger.warning(f"User {user_id} not found")
            raise NotFoundError(f"User {user_id} not found")
        
        # Count memories before deletion
        count_query = select(func.count()).select_from(Memory).where(Memory.user_id == user_id)
        count_result = await session.execute(count_query)
        deleted_count = count_result.scalar() or 0
        
        # Delete all memories for user
        delete_query = delete(Memory).where(Memory.user_id == user_id)
        await session.execute(delete_query)
        await session.commit()
        
        logger.info(f"Deleted {deleted_count} memories for user {user_id}")
        
        return DeleteMemoriesResponse(deleted_count=deleted_count)
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user memories: {str(e)}")
        await session.rollback()
        raise DatabaseError(f"Failed to delete user memories: {str(e)}")


async def build_user_context(
    session: AsyncSession,
    user_id: UUID,
) -> UserContextResponse:
    """
    Build user context for AI by combining recent conversations and important memories.
    
    Args:
        session: Database session
        user_id: User ID
        
    Returns:
        UserContextResponse with formatted context string
        
    Raises:
        NotFoundError: If user doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Building context for user {user_id}")
        
        # Check if user exists
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if user is None:
            logger.warning(f"User {user_id} not found")
            raise NotFoundError(f"User {user_id} not found")
        
        context_parts = []
        
        # Fetch recent conversations (last 5)
        conv_query = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.timestamp.desc())
            .limit(5)
        )
        conv_result = await session.execute(conv_query)
        conversations = conv_result.scalars().all()
        
        if conversations:
            context_parts.append("Recent Conversations:")
            for conv in conversations:
                context_parts.append(f"- {conv.user_message[:100]}...")
        
        # Fetch important memories (high and medium importance)
        mem_query = (
            select(Memory)
            .where(
                and_(
                    Memory.user_id == user_id,
                    or_(
                        Memory.importance == MemoryImportance.HIGH,
                        Memory.importance == MemoryImportance.MEDIUM,
                    ),
                )
            )
            .order_by(Memory.importance.desc(), Memory.created_at.desc())
            .limit(10)
        )
        mem_result = await session.execute(mem_query)
        memories = mem_result.scalars().all()
        
        if memories:
            context_parts.append("\nImportant Memories:")
            for mem in memories:
                context_parts.append(f"- [{mem.category.value}] {mem.title}: {mem.content[:100]}...")
        
        # Build final context string
        if context_parts:
            context = "\n".join(context_parts)
        else:
            context = "No previous context available."
        
        logger.info(f"Context built successfully for user {user_id}")
        
        return UserContextResponse(context=context)
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to build user context: {str(e)}")
        raise DatabaseError(f"Failed to build user context: {str(e)}")


# Rule-based memory extraction patterns
MEMORY_PATTERNS = [
    # Personal Information
    (r"(?:my|I am|I'm)\s+(?:birthday|born|age)", MemoryCategory.PERSONAL_INFORMATION),
    (r"(?:my|I)\s+(?:name|called)", MemoryCategory.PERSONAL_INFORMATION),
    (r"(?:I live|my address|my location)", MemoryCategory.PERSONAL_INFORMATION),
    (r"(?:my phone|my email|my contact)", MemoryCategory.PERSONAL_INFORMATION),
    
    # Preferences
    (r"(?:I am|I'm)\s+(?:vegetarian|vegan)", MemoryCategory.PREFERENCE),
    (r"(?:I love|I like|I enjoy|I prefer)\s+\w+", MemoryCategory.PREFERENCE),
    (r"(?:I hate|I dislike|I don't like)\s+\w+", MemoryCategory.PREFERENCE),
    (r"(?:dark mode|light mode|theme)", MemoryCategory.PREFERENCE),
    
    # Work
    (r"(?:I work|I'm working|my job|my profession|my career)", MemoryCategory.WORK),
    (r"(?:software engineer|developer|manager|analyst)", MemoryCategory.WORK),
    (r"(?:my company|my organization|my workplace)", MemoryCategory.WORK),
    
    # Education
    (r"(?:I study|I'm studying|my major|my degree)", MemoryCategory.EDUCATION),
    (r"(?:university|college|school|student)", MemoryCategory.EDUCATION),
    (r"(?:my exam|my test|my class|my course)", MemoryCategory.EDUCATION),
    
    # Health
    (r"(?:my health|I'm sick|I have|I suffer from)", MemoryCategory.HEALTH),
    (r"(?:allergy|medication|treatment|doctor)", MemoryCategory.HEALTH),
    
    # Reminder
    (r"(?:remind me|don't forget|remember to|I need to)", MemoryCategory.REMINDER),
    (r"(?:tomorrow|next week|upcoming|scheduled)", MemoryCategory.REMINDER),
    (r"(?:appointment|meeting|deadline|due date)", MemoryCategory.REMINDER),
]


async def extract_memory_from_chat(
    session: AsyncSession,
    user_id: UUID,
    message: str,
) -> Optional[MemoryResponse]:
    """
    Extract memory from user message using rule-based patterns.
    Updates existing memory if similar content exists, otherwise creates new.
    
    Args:
        session: Database session
        user_id: User ID
        message: User message to analyze
        
    Returns:
        MemoryResponse if memory extracted/updated, None otherwise
        
    Raises:
        NotFoundError: If user doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Extracting memory from message for user {user_id}")
        
        # Check if user exists
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if user is None:
            logger.warning(f"User {user_id} not found")
            raise NotFoundError(f"User {user_id} not found")
        
        message_lower = message.lower()
        
        # Try to match patterns
        for pattern, category in MEMORY_PATTERNS:
            if re.search(pattern, message_lower, re.IGNORECASE):
                # Extract relevant content (simple extraction)
                content = message.strip()
                
                # Check for similar existing memory
                similarity_query = select(Memory).where(
                    and_(
                        Memory.user_id == user_id,
                        Memory.category == category,
                    )
                )
                sim_result = await session.execute(similarity_query)
                existing_memories = sim_result.scalars().all()
                
                # Check for content similarity (simple check)
                for existing in existing_memories:
                    # Simple similarity check: if words overlap significantly
                    existing_words = set(existing.content.lower().split())
                    message_words = set(message_lower.split())
                    overlap = len(existing_words & message_words)
                    
                    if overlap >= 3:  # Threshold for similarity
                        # Update existing memory
                        logger.info(f"Updating existing memory {existing.id}")
                        existing.content = content
                        existing.updated_at = datetime.now(timezone.utc)
                        await session.commit()
                        await session.refresh(existing)
                        
                        return MemoryResponse(
                            id=str(existing.id),
                            user_id=str(existing.user_id),
                            title=existing.title,
                            content=existing.content,
                            category=existing.category.value,
                            importance=existing.importance.value,
                            created_at=existing.created_at.isoformat(),
                            updated_at=existing.updated_at.isoformat(),
                        )
                
                # Create new memory
                title = f"{category.value.replace('_', ' ').title()}"
                memory = Memory(
                    id=uuid4(),
                    user_id=user_id,
                    title=title,
                    content=content,
                    category=category,
                    importance=MemoryImportance.MEDIUM,
                )
                
                session.add(memory)
                await session.commit()
                await session.refresh(memory)
                
                logger.info(f"New memory {memory.id} extracted and created")
                
                return MemoryResponse(
                    id=str(memory.id),
                    user_id=str(memory.user_id),
                    title=memory.title,
                    content=memory.content,
                    category=memory.category.value,
                    importance=memory.importance.value,
                    created_at=memory.created_at.isoformat(),
                    updated_at=memory.updated_at.isoformat(),
                )
        
        # No pattern matched
        logger.info(f"No memory pattern matched in message")
        return None
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to extract memory: {str(e)}")
        raise DatabaseError(f"Failed to extract memory: {str(e)}")
