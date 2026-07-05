from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Tuple
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from sqlalchemy.orm import selectinload

from app.models.ai_metadata import AIMetadata
from app.models.conversation import Conversation
from app.models.user import User
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationResponse,
    ConversationHistoryResponse,
    DeleteHistoryResponse,
)

logger = logging.getLogger(__name__)


class AIServiceError(Exception):
    """Exception raised when AI service fails."""
    pass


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


async def call_ai_service(message: str) -> str:
    """
    Placeholder function for AI service (deprecated).
    Use AI Engine instead.
    
    Args:
        message: User's message
        
    Returns:
        AI response string
        
    Raises:
        AIServiceError: If AI service fails
    """
    try:
        logger.info(f"Calling AI service with message: {message[:50]}...")
        
        # Placeholder: In production, replace with actual AI API call
        # Example: response = openai.ChatCompletion.create(...)
        
        # Simulate AI response
        if not message or not message.strip():
            raise AIServiceError("Empty message provided to AI service")
        
        response = f"AI placeholder response to: {message}"
        logger.info("AI service call successful")
        return response
        
    except Exception as e:
        logger.error(f"AI service failed: {str(e)}")
        raise AIServiceError(f"AI service failed: {str(e)}")


async def store_ai_metadata(
    session: AsyncSession,
    user_id: UUID,
    conversation_id: UUID,
    prompt: str,
    response: str,
    provider: str,
    model: str,
    latency: float,
    tokens_used: int,
    temperature: float,
) -> AIMetadata:
    """
    Store AI request/response metadata in database.
    
    Args:
        session: Database session
        user_id: User ID
        conversation_id: Conversation ID
        prompt: The prompt sent to AI
        response: The AI response
        provider: Provider name (openai, gemini, ollama)
        model: Model name
        latency: Response time in seconds
        tokens_used: Number of tokens used
        temperature: Temperature used for generation
        
    Returns:
        Created AIMetadata object
        
    Raises:
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Storing AI metadata for conversation {conversation_id}")
        
        metadata = AIMetadata(
            user_id=user_id,
            conversation_id=conversation_id,
            prompt=prompt,
            response=response,
            provider=provider,
            model=model,
            latency=latency,
            tokens_used=tokens_used,
            temperature=temperature,
        )
        
        session.add(metadata)
        await session.commit()
        await session.refresh(metadata)
        
        logger.info(f"AI metadata stored successfully for conversation {conversation_id}")
        return metadata
        
    except Exception as e:
        logger.error(f"Failed to store AI metadata: {str(e)}")
        await session.rollback()
        raise DatabaseError(f"Failed to store AI metadata: {str(e)}")


async def store_conversation(
    session: AsyncSession,
    conversation_id: UUID,
    user_id: UUID,
    user_message: str,
    ai_response: str,
) -> Conversation:
    """
    Store conversation in database.
    
    Args:
        session: Database session
        conversation_id: Unique conversation ID
        user_id: User ID
        user_message: User's message
        ai_response: AI's response
        
    Returns:
        Created Conversation object
        
    Raises:
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Storing conversation {conversation_id} for user {user_id}")
        
        conversation = Conversation(
            id=conversation_id,
            user_id=user_id,
            user_message=user_message,
            ai_response=ai_response,
            timestamp=datetime.now(timezone.utc),
        )
        
        session.add(conversation)
        await session.commit()
        await session.refresh(conversation)
        
        logger.info(f"Conversation {conversation_id} stored successfully")
        return conversation
        
    except Exception as e:
        logger.error(f"Failed to store conversation: {str(e)}")
        await session.rollback()
        raise DatabaseError(f"Failed to store conversation: {str(e)}")


async def process_chat(
    session: AsyncSession,
    request: ChatRequest,
) -> ChatResponse:
    """
    Process chat request: validate, call AI, store conversation, return response.
    
    Args:
        session: Database session
        request: Chat request with user_id and message
        
    Returns:
        Chat response with AI response, conversation_id, and timestamp
        
    Raises:
        ValueError: If message is empty
        AIServiceError: If AI service fails
        DatabaseError: If database operation fails
    """
    # Validate message is not empty
    if not request.message or not request.message.strip():
        logger.warning("Empty message received")
        raise ValueError("Message cannot be empty")
    
    logger.info(f"Processing chat request for user {request.user_id}")
    
    # Generate conversation ID
    conversation_id = uuid4()
    
    try:
        # Import AI Engine lazily to avoid circular import
        from app.ai.provider import get_ai_engine
        
        # Get AI Engine
        ai_engine = get_ai_engine(session)
        
        # Generate AI response with context
        ai_response, prompt = await ai_engine.generate_response(
            user_id=str(request.user_id),
            user_message=request.message,
            temperature=0.7,
        )
        
        # Store conversation in database
        conversation = await store_conversation(
            session=session,
            conversation_id=conversation_id,
            user_id=request.user_id,
            user_message=request.message,
            ai_response=ai_response.response,
        )
        
        # Store AI metadata
        await store_ai_metadata(
            session=session,
            user_id=request.user_id,
            conversation_id=conversation_id,
            prompt=prompt,
            response=ai_response.response,
            provider=ai_response.provider,
            model=ai_response.model,
            latency=ai_response.response_time,
            tokens_used=ai_response.tokens_used,
            temperature=0.7,
        )
        
        # Return response
        return ChatResponse(
            response=ai_response.response,
            conversation_id=str(conversation.id),
            timestamp=conversation.timestamp.isoformat(),
        )
        
    except AIServiceError as e:
        logger.error(f"AI service error during chat processing: {str(e)}")
        raise
    except DatabaseError as e:
        logger.error(f"Database error during chat processing: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error during chat processing: {str(e)}")
        raise


async def get_user_history(
    session: AsyncSession,
    user_id: UUID,
    page: int = 1,
    limit: int = 20,
) -> ConversationHistoryResponse:
    """
    Get conversation history for a user with pagination.
    
    Args:
        session: Database session
        user_id: User ID
        page: Page number (1-indexed, default 1)
        limit: Items per page (default 20, max 100)
        
    Returns:
        ConversationHistoryResponse with paginated conversations
        
    Raises:
        ValidationError: If pagination parameters are invalid
        NotFoundError: If user doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Fetching conversation history for user {user_id}, page {page}, limit {limit}")
        
        # Validate pagination parameters
        page, limit = validate_pagination_params(page, limit)
        
        # Check if user exists
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if user is None:
            logger.warning(f"User {user_id} not found")
            raise NotFoundError(f"User {user_id} not found")
        
        # Get total count
        count_query = select(func.count()).select_from(Conversation).where(Conversation.user_id == user_id)
        total_result = await session.execute(count_query)
        total_conversations = total_result.scalar() or 0
        
        # Calculate pagination
        offset = calculate_pagination_offset(page, limit)
        total_pages = calculate_total_pages(total_conversations, limit)
        
        # Get conversations (newest first)
        query = (
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.timestamp.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await session.execute(query)
        conversations = result.scalars().all()
        
        # Convert to response format
        conversation_responses = [
            ConversationResponse(
                conversation_id=str(conv.id),
                user_message=conv.user_message,
                ai_response=conv.ai_response,
                timestamp=conv.timestamp.isoformat(),
            )
            for conv in conversations
        ]
        
        logger.info(f"Retrieved {len(conversation_responses)} conversations for user {user_id}")
        
        return ConversationHistoryResponse(
            total_conversations=total_conversations,
            current_page=page,
            total_pages=total_pages,
            conversations=conversation_responses,
        )
        
    except (ValidationError, NotFoundError) as e:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch conversation history: {str(e)}")
        raise DatabaseError(f"Failed to fetch conversation history: {str(e)}")


async def get_conversation_by_id(
    session: AsyncSession,
    conversation_id: UUID,
) -> ConversationResponse:
    """
    Get a single conversation by ID.
    
    Args:
        session: Database session
        conversation_id: Conversation ID
        
    Returns:
        ConversationResponse with conversation details
        
    Raises:
        NotFoundError: If conversation doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Fetching conversation {conversation_id}")
        
        query = select(Conversation).where(Conversation.id == conversation_id)
        result = await session.execute(query)
        conversation = result.scalar_one_or_none()
        
        if conversation is None:
            logger.warning(f"Conversation {conversation_id} not found")
            raise NotFoundError(f"Conversation {conversation_id} not found")
        
        logger.info(f"Conversation {conversation_id} found")
        
        return ConversationResponse(
            conversation_id=str(conversation.id),
            user_message=conversation.user_message,
            ai_response=conversation.ai_response,
            timestamp=conversation.timestamp.isoformat(),
        )
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch conversation: {str(e)}")
        raise DatabaseError(f"Failed to fetch conversation: {str(e)}")


async def delete_conversation(
    session: AsyncSession,
    conversation_id: UUID,
) -> None:
    """
    Delete a single conversation by ID.
    
    Args:
        session: Database session
        conversation_id: Conversation ID
        
    Raises:
        NotFoundError: If conversation doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Deleting conversation {conversation_id}")
        
        # Check if conversation exists
        query = select(Conversation).where(Conversation.id == conversation_id)
        result = await session.execute(query)
        conversation = result.scalar_one_or_none()
        
        if conversation is None:
            logger.warning(f"Conversation {conversation_id} not found")
            raise NotFoundError(f"Conversation {conversation_id} not found")
        
        # Delete conversation
        delete_query = delete(Conversation).where(Conversation.id == conversation_id)
        await session.execute(delete_query)
        await session.commit()
        
        logger.info(f"Conversation {conversation_id} deleted successfully")
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to delete conversation: {str(e)}")
        await session.rollback()
        raise DatabaseError(f"Failed to delete conversation: {str(e)}")


async def delete_user_history(
    session: AsyncSession,
    user_id: UUID,
) -> DeleteHistoryResponse:
    """
    Delete all conversations for a user.
    
    Args:
        session: Database session
        user_id: User ID
        
    Returns:
        DeleteHistoryResponse with number of deleted conversations
        
    Raises:
        NotFoundError: If user doesn't exist
        DatabaseError: If database operation fails
    """
    try:
        logger.info(f"Deleting all conversations for user {user_id}")
        
        # Check if user exists
        user_result = await session.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if user is None:
            logger.warning(f"User {user_id} not found")
            raise NotFoundError(f"User {user_id} not found")
        
        # Count conversations before deletion
        count_query = select(func.count()).select_from(Conversation).where(Conversation.user_id == user_id)
        count_result = await session.execute(count_query)
        deleted_count = count_result.scalar() or 0
        
        # Delete all conversations for user
        delete_query = delete(Conversation).where(Conversation.user_id == user_id)
        await session.execute(delete_query)
        await session.commit()
        
        logger.info(f"Deleted {deleted_count} conversations for user {user_id}")
        
        return DeleteHistoryResponse(deleted_count=deleted_count)
        
    except NotFoundError as e:
        raise
    except Exception as e:
        logger.error(f"Failed to delete user history: {str(e)}")
        await session.rollback()
        raise DatabaseError(f"Failed to delete user history: {str(e)}")
