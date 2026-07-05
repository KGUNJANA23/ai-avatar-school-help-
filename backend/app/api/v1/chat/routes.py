from __future__ import annotations

import logging
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.models.chat_message import ChatMessage
from app.models.chat_session import ChatSession
from app.models.enums import ChatMessageSender
from app.models.user import User
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
    ConversationResponse,
    DeleteHistoryResponse,
)
from app.services.chat_service import (
    AIServiceError,
    DatabaseError,
    NotFoundError,
    ValidationError,
    delete_conversation,
    delete_user_history,
    get_conversation_by_id,
    get_user_history,
    process_chat,
)
from sqlalchemy import select

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])
DEMO_USER_EMAIL = "demo@aether.local"


class MessageCreate(BaseModel):
    session_id: str
    sender: str
    message: str
    response_time: float | None = None


class SessionCreate(BaseModel):
    session_title: str = "New Session"


async def get_or_create_demo_user(session: AsyncSession) -> User:
    result = await session.execute(select(User).where(User.email == DEMO_USER_EMAIL))
    user = result.scalar_one_or_none()
    if user is not None:
        return user

    user = User(
        id=uuid4(),
        full_name="Aether Demo",
        email=DEMO_USER_EMAIL,
        password_hash="authentication-disabled",
    )
    session.add(user)
    await session.flush()
    await session.refresh(user)
    return user


@router.get("/sessions")
async def list_sessions(
    session: AsyncSession = Depends(get_db_session),
):
    result = await session.execute(
        select(ChatSession)
        .order_by(ChatSession.updated_at.desc())
    )
    sessions = result.scalars().all()
    return [
        {
            "id": str(s.id),
            "session_title": s.session_title,
            "status": s.status.value,
            "created_at": s.created_at.isoformat(),
            "updated_at": s.updated_at.isoformat(),
        }
        for s in sessions
    ]


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_session(
    payload: SessionCreate,
    session: AsyncSession = Depends(get_db_session),
):
    demo_user = await get_or_create_demo_user(session)
    new_session = ChatSession(
        id=uuid4(),
        user_id=demo_user.id,
        session_title=payload.session_title,
    )
    session.add(new_session)
    await session.commit()
    await session.refresh(new_session)
    return {
        "id": str(new_session.id),
        "session_title": new_session.session_title,
        "status": new_session.status.value,
        "created_at": new_session.created_at.isoformat(),
    }


@router.get("/messages/{session_id}")
async def get_messages(
    session_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    try:
        sid = UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid session_id")

    result = await session.execute(
        select(ChatMessage)
        .where(ChatMessage.session_id == sid)
        .order_by(ChatMessage.timestamp.asc())
    )
    messages = result.scalars().all()
    return [
        {
            "id": str(m.id),
            "session_id": str(m.session_id),
            "sender": m.sender.value,
            "message": m.message,
            "response_time": m.response_time,
            "created_at": m.timestamp.isoformat(),
        }
        for m in messages
    ]


@router.post("/messages", status_code=status.HTTP_201_CREATED)
async def save_message(
    payload: MessageCreate,
    session: AsyncSession = Depends(get_db_session),
):
    try:
        sid = UUID(payload.session_id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid session_id")

    # Check session exists
    result = await session.execute(select(ChatSession).where(ChatSession.id == sid))
    chat_session = result.scalar_one_or_none()
    if chat_session is None:
        demo_user = await get_or_create_demo_user(session)
        chat_session = ChatSession(
            id=sid,
            user_id=demo_user.id,
            session_title="Aether Demo Session",
        )
        session.add(chat_session)
        await session.flush()

    sender_map = {"user": ChatMessageSender.USER, "avatar": ChatMessageSender.AI, "ai": ChatMessageSender.AI}
    sender = sender_map.get(payload.sender.lower(), ChatMessageSender.USER)

    msg = ChatMessage(
        id=uuid4(),
        session_id=sid,
        sender=sender,
        message=payload.message,
        response_time=payload.response_time,
    )
    session.add(msg)
    await session.commit()
    await session.refresh(msg)
    return {
        "id": str(msg.id),
        "session_id": str(msg.session_id),
        "sender": msg.sender.value,
        "message": msg.message,
        "created_at": msg.timestamp.isoformat(),
    }


@router.post(
    "/",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
    summary="Send a message to AI",
    description="Processes a user message through the AI service and stores the conversation in the database.",
    responses={
        200: {"description": "Successful AI response"},
        400: {"description": "Invalid request (empty message)"},
        500: {"description": "AI service or database failure"},
    },
)
async def chat(
    request: ChatRequest,
    session: AsyncSession = Depends(get_db_session),
):
    """
    POST /chat endpoint
    
    Accepts a user message and returns an AI response.
    Stores the conversation in the database.
    
    Args:
        request: ChatRequest containing user_id and message
        session: Database session
        
    Returns:
        ChatResponse with AI response, conversation_id, and timestamp
        
    Raises:
        HTTPException 400: If message is empty
        HTTPException 500: If AI service or database fails
    """
    try:
        logger.info(f"Received chat request from user {request.user_id}")
        
        # Process chat through service layer
        response = await process_chat(session, request)
        
        logger.info(f"Chat request processed successfully for conversation {response.conversation_id}")
        return response
        
    except ValueError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except AIServiceError as e:
        logger.error(f"AI service error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AI service failed. Please try again later.",
        )
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to store conversation. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in chat endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.get(
    "/history/{user_id}",
    response_model=ConversationHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get conversation history for a user",
    description="Retrieves paginated conversation history for a specific user, sorted by newest first.",
    responses={
        200: {"description": "Successful retrieval of conversation history"},
        400: {"description": "Invalid UUID or pagination parameters"},
        404: {"description": "User not found"},
        500: {"description": "Database error"},
    },
)
async def get_history(
    user_id: str,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    limit: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
    session: AsyncSession = Depends(get_db_session),
):
    """
    GET /chat/history/{user_id} endpoint
    
    Retrieves paginated conversation history for a user.
    
    Args:
        user_id: User ID (UUID string)
        page: Page number (default 1, min 1)
        limit: Items per page (default 20, min 1, max 100)
        session: Database session
        
    Returns:
        ConversationHistoryResponse with paginated conversations
        
    Raises:
        HTTPException 400: If UUID is invalid or pagination params are invalid
        HTTPException 404: If user is not found
        HTTPException 500: If database operation fails
    """
    try:
        # Validate UUID
        try:
            user_uuid = UUID(user_id)
        except ValueError:
            logger.warning(f"Invalid UUID format: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user_id format. Must be a valid UUID.",
            )
        
        logger.info(f"Fetching history for user {user_id}, page {page}, limit {limit}")
        
        # Get history through service layer
        history = await get_user_history(session, user_uuid, page, limit)
        
        logger.info(f"Successfully retrieved history for user {user_id}")
        return history
        
    except ValidationError as e:
        logger.warning(f"Validation error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except NotFoundError as e:
        logger.warning(f"Not found error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation history. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_history endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.get(
    "/conversation/{conversation_id}",
    response_model=ConversationResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single conversation",
    description="Retrieves a single conversation by its ID.",
    responses={
        200: {"description": "Successful retrieval of conversation"},
        400: {"description": "Invalid UUID format"},
        404: {"description": "Conversation not found"},
        500: {"description": "Database error"},
    },
)
async def get_conversation(
    conversation_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """
    GET /chat/conversation/{conversation_id} endpoint
    
    Retrieves a single conversation by ID.
    
    Args:
        conversation_id: Conversation ID (UUID string)
        session: Database session
        
    Returns:
        ConversationResponse with conversation details
        
    Raises:
        HTTPException 400: If UUID is invalid
        HTTPException 404: If conversation is not found
        HTTPException 500: If database operation fails
    """
    try:
        # Validate UUID
        try:
            conv_uuid = UUID(conversation_id)
        except ValueError:
            logger.warning(f"Invalid UUID format: {conversation_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid conversation_id format. Must be a valid UUID.",
            )
        
        logger.info(f"Fetching conversation {conversation_id}")
        
        # Get conversation through service layer
        conversation = await get_conversation_by_id(session, conv_uuid)
        
        logger.info(f"Successfully retrieved conversation {conversation_id}")
        return conversation
        
    except NotFoundError as e:
        logger.warning(f"Not found error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve conversation. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_conversation endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.delete(
    "/conversation/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a conversation",
    description="Deletes a single conversation by its ID.",
    responses={
        204: {"description": "Conversation deleted successfully"},
        400: {"description": "Invalid UUID format"},
        404: {"description": "Conversation not found"},
        500: {"description": "Database error"},
    },
)
async def delete_single_conversation(
    conversation_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """
    DELETE /chat/conversation/{conversation_id} endpoint
    
    Deletes a single conversation by ID.
    
    Args:
        conversation_id: Conversation ID (UUID string)
        session: Database session
        
    Returns:
        204 No Content on success
        
    Raises:
        HTTPException 400: If UUID is invalid
        HTTPException 404: If conversation is not found
        HTTPException 500: If database operation fails
    """
    try:
        # Validate UUID
        try:
            conv_uuid = UUID(conversation_id)
        except ValueError:
            logger.warning(f"Invalid UUID format: {conversation_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid conversation_id format. Must be a valid UUID.",
            )
        
        logger.info(f"Deleting conversation {conversation_id}")
        
        # Delete conversation through service layer
        await delete_conversation(session, conv_uuid)
        
        logger.info(f"Successfully deleted conversation {conversation_id}")
        return None
        
    except NotFoundError as e:
        logger.warning(f"Not found error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete conversation. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in delete_conversation endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.delete(
    "/history/{user_id}",
    response_model=DeleteHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete all conversations for a user",
    description="Deletes all conversations for a specific user and returns the count of deleted conversations.",
    responses={
        200: {"description": "Conversations deleted successfully"},
        400: {"description": "Invalid UUID format"},
        404: {"description": "User not found"},
        500: {"description": "Database error"},
    },
)
async def delete_all_history(
    user_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """
    DELETE /chat/history/{user_id} endpoint
    
    Deletes all conversations for a user.
    
    Args:
        user_id: User ID (UUID string)
        session: Database session
        
    Returns:
        DeleteHistoryResponse with count of deleted conversations
        
    Raises:
        HTTPException 400: If UUID is invalid
        HTTPException 404: If user is not found
        HTTPException 500: If database operation fails
    """
    try:
        # Validate UUID
        try:
            user_uuid = UUID(user_id)
        except ValueError:
            logger.warning(f"Invalid UUID format: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid user_id format. Must be a valid UUID.",
            )
        
        logger.info(f"Deleting all conversations for user {user_id}")
        
        # Delete history through service layer
        result = await delete_user_history(session, user_uuid)
        
        logger.info(f"Successfully deleted {result.deleted_count} conversations for user {user_id}")
        return result
        
    except NotFoundError as e:
        logger.warning(f"Not found error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except DatabaseError as e:
        logger.error(f"Database error: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete conversation history. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in delete_all_history endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.post(
    "/stream",
    status_code=status.HTTP_200_OK,
    summary="Send a message to AI with streaming response",
    description="Processes a user message through the AI service and returns a streaming response.",
    responses={
        200: {"description": "Successful AI streaming response"},
        400: {"description": "Invalid request (empty message)"},
        500: {"description": "AI service or database failure"},
    },
)
async def chat_stream(
    request: ChatRequest,
    session: AsyncSession = Depends(get_db_session),
):
    """
    POST /chat/stream endpoint
    
    Accepts a user message and returns a streaming AI response.
    
    Args:
        request: ChatRequest containing user_id and message
        session: Database session
        
    Returns:
        StreamingResponse with AI response chunks
        
    Raises:
        HTTPException 400: If message is empty
        HTTPException 500: If AI service or database fails
    """
    try:
        logger.info(f"Received streaming chat request from user {request.user_id}")
        
        # Validate message
        if not request.message or not request.message.strip():
            logger.warning("Empty message received")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Message cannot be empty",
            )
        
        async def generate():
            """Generator for streaming response."""
            try:
                # Import AI Engine lazily to avoid circular import
                from app.ai.provider import get_ai_engine
                
                # Get AI Engine
                ai_engine = get_ai_engine(session)
                
                # Stream AI response with context
                async for chunk in ai_engine.stream_response(
                    user_id=str(request.user_id),
                    user_message=request.message,
                    temperature=0.7,
                ):
                    yield chunk
                    
            except Exception as e:
                logger.error(f"Error in streaming: {str(e)}")
                yield f"\n\n[Error: {str(e)}]"
        
        logger.info(f"Starting streaming chat for user {request.user_id}")
        return StreamingResponse(
            generate(),
            media_type="text/plain",
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in chat_stream endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )
