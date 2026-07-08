from __future__ import annotations

import logging
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_user
from app.database.session import get_db_session
from app.models.enums import ChatMessageSender, ChatSessionStatus
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    ConversationHistoryResponse,
    ConversationResponse,
    DeleteHistoryResponse,
)
from app.schemas.chat_message import ChatMessageResponse
from app.schemas.chat_session import (
    ChatSessionResponse,
    MessageListResponse,
    SessionListResponse,
    SessionUpdateRequest,
)
from app.schemas.common import SchemaBase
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
from app.services.chat_session_service import ChatSessionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


# ---------------------------------------------------------------------------
# Request bodies
# ---------------------------------------------------------------------------

class SessionCreateRequest(SchemaBase):
    session_title: str = Field(default="New Chat", min_length=1, max_length=255)


class MessageSaveRequest(SchemaBase):
    sender: ChatMessageSender
    message: str = Field(min_length=1)
    response_time: float | None = None


class CompatMessageSaveRequest(SchemaBase):
    session_id: UUID
    sender: ChatMessageSender
    message: str = Field(min_length=1)


class ChatMessageCompatResponse(SchemaBase):
    id: UUID
    session_id: UUID
    sender: ChatMessageSender
    message: str
    response_time: float | None = None
    created_at: datetime


# ---------------------------------------------------------------------------
# Session routes  (all require JWT authentication)
# ---------------------------------------------------------------------------

@router.get(
    "/sessions",
    response_model=SessionListResponse,
    status_code=status.HTTP_200_OK,
    summary="List the authenticated user's chat sessions",
    description="Retrieves a paginated list of chat sessions owned by the authenticated user.",
    responses={
        200: {"description": "List of sessions retrieved successfully", "model": SessionListResponse},
        401: {"description": "Not authenticated"},
        500: {"description": "Database or server error"},
    },
)
async def list_sessions(
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    filter_status: ChatSessionStatus | None = Query(None, description="Filter by session status"),
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> SessionListResponse:
    try:
        logger.info(f"User {current_user.id} requested listing of chat sessions (page {page}, page_size {page_size})")
        response = await ChatSessionService.list_sessions(
            db, current_user.id, page=page, page_size=page_size, filter_status=filter_status
        )
        logger.info(f"Successfully retrieved {len(response.items)} sessions for user {current_user.id}")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing chat sessions for user {current_user.id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while listing sessions.",
        )


@router.post(
    "/sessions",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new chat session",
    description="Creates a new active chat session for the authenticated user.",
    responses={
        201: {"description": "Session created successfully", "model": ChatSessionResponse},
        400: {"description": "Invalid input parameters"},
        401: {"description": "Not authenticated"},
        500: {"description": "Database or server error"},
    },
)
async def create_session(
    payload: SessionCreateRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> ChatSessionResponse:
    try:
        logger.info(f"User {current_user.id} requested creation of a new chat session: '{payload.session_title}'")
        response = await ChatSessionService.create_session(db, current_user.id, payload.session_title)
        logger.info(f"Successfully created chat session {response.id} for user {current_user.id}")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating chat session for user {current_user.id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while creating the session.",
        )


@router.get(
    "/sessions/{session_id}",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single chat session (ownership validated)",
    description="Retrieves details of a single chat session. Enforces ownership check.",
    responses={
        200: {"description": "Session details retrieved successfully", "model": ChatSessionResponse},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — You can only access your own sessions"},
        404: {"description": "Session not found"},
        500: {"description": "Database or server error"},
    },
)
async def get_session(
    session_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> ChatSessionResponse:
    try:
        logger.info(f"User {current_user.id} fetching session details for: {session_id}")
        response = await ChatSessionService.get_session(db, session_id, current_user.id)
        logger.info(f"Successfully retrieved session details for {session_id}")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving chat session {session_id} for user {current_user.id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while retrieving the session.",
        )


@router.patch(
    "/sessions/{session_id}",
    response_model=ChatSessionResponse,
    status_code=status.HTTP_200_OK,
    summary="Update session title or status (ownership validated)",
    description="Updates the title or status of an existing chat session. Enforces ownership check.",
    responses={
        200: {"description": "Session updated successfully", "model": ChatSessionResponse},
        400: {"description": "Invalid update data"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — You can only update your own sessions"},
        404: {"description": "Session not found"},
        500: {"description": "Database or server error"},
    },
)
async def update_session(
    session_id: UUID,
    payload: SessionUpdateRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> ChatSessionResponse:
    try:
        logger.info(f"User {current_user.id} updating session {session_id} fields: {payload.model_dump(exclude_unset=True)}")
        response = await ChatSessionService.update_session(db, session_id, current_user.id, payload)
        logger.info(f"Successfully updated chat session {session_id}")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating chat session {session_id} for user {current_user.id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while updating the session.",
        )


@router.delete(
    "/sessions/{session_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a chat session and all its messages (ownership validated)",
    description="Deletes a chat session and all messages within it. Enforces ownership check.",
    responses={
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — You can only delete your own sessions"},
        404: {"description": "Session not found"},
        500: {"description": "Database or server error"},
    },
)
async def delete_session(
    session_id: UUID,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
):
    try:
        logger.info(f"User {current_user.id} requested deletion of session {session_id}")
        await ChatSessionService.delete_session(db, session_id, current_user.id)
        logger.info(f"Successfully deleted chat session {session_id} and all related messages")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting chat session {session_id} for user {current_user.id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while deleting the session.",
        )


# ---------------------------------------------------------------------------
# Message routes  (nested under sessions, all require JWT authentication)
# ---------------------------------------------------------------------------

@router.get(
    "/sessions/{session_id}/messages",
    response_model=MessageListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get message history for a session (ownership validated)",
    description="Retrieves paginated message history for a given chat session. Enforces ownership check.",
    responses={
        200: {"description": "Message history retrieved successfully", "model": MessageListResponse},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — You can only access messages in your own sessions"},
        404: {"description": "Session not found"},
        500: {"description": "Database or server error"},
    },
)
async def get_messages(
    session_id: UUID,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    page_size: int = Query(50, ge=1, le=200, description="Items per page"),
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> MessageListResponse:
    try:
        logger.info(f"User {current_user.id} fetching messages for session {session_id} (page {page})")
        response = await ChatSessionService.get_messages(
            db, session_id, current_user.id, page=page, page_size=page_size
        )
        logger.info(f"Successfully retrieved {len(response.items)} messages for session {session_id}")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving session messages for session {session_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while retrieving messages.",
        )


@router.post(
    "/sessions/{session_id}/messages",
    response_model=ChatMessageResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save a message to a session (ownership validated)",
    description="Saves a new chat message to a session. Enforces ownership check.",
    responses={
        201: {"description": "Message saved successfully", "model": ChatMessageResponse},
        400: {"description": "Invalid input parameters"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — You can only post to your own sessions"},
        404: {"description": "Session not found"},
        500: {"description": "Database or server error"},
    },
)
async def save_message(
    session_id: UUID,
    payload: MessageSaveRequest,
    db: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
) -> ChatMessageResponse:
    try:
        logger.info(f"User {current_user.id} saving new message to session {session_id} (sender: {payload.sender.value})")
        response = await ChatSessionService.save_message(
            db,
            session_id=session_id,
            user_id=current_user.id,
            sender=payload.sender,
            message=payload.message,
            response_time=payload.response_time,
        )
        logger.info(f"Successfully saved chat message {response.id} to session {session_id}")
        return response
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error saving session message to session {session_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while saving the message.",
        )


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
        
        # Ensure user exists for demo / public access
        from app.models.user import User
        from app.models.enums import UserRole
        from app.utils.security import hash_password
        
        user_check = await session.get(User, request.user_id)
        if user_check is None:
            logger.info(f"User {request.user_id} not found in database. Provisioning demo user profile.")
            user_check = User(
                id=request.user_id,
                full_name="Demo User",
                email=f"demo_{request.user_id}@example.com",
                password_hash=hash_password("DemoPassword123!"),
                role=UserRole.STUDENT,
            )
            session.add(user_check)
            await session.flush()
        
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


@router.post(
    "/stream",
    summary="Stream message responses token-by-token",
)
async def chat_stream(
    request: ChatRequest,
    session: AsyncSession = Depends(get_db_session),
):
    """
    POST /chat/stream endpoint
    
    Streams the AI response chunk-by-chunk and saves to database in the background.
    """
    from app.models.user import User
    from app.models.enums import UserRole
    from app.utils.security import hash_password
    from uuid import uuid4
    from fastapi.responses import StreamingResponse
    import asyncio
    
    user_check = await session.get(User, request.user_id)
    if user_check is None:
        logger.info(f"User {request.user_id} not found. Provisioning dummy user profile.")
        user_check = User(
            id=request.user_id,
            full_name="Demo User",
            email=f"demo_{request.user_id}@example.com",
            password_hash=hash_password("DemoPassword123!"),
            role=UserRole.STUDENT,
        )
        session.add(user_check)
        await session.flush()
        await session.commit()

    from app.ai.provider import get_ai_engine
    ai_engine = get_ai_engine(session)
    
    # Resolve the active language to direct LLM response format
    lang_header = request.language or "en-US"
    avatar_param = request.avatar or "aria"
    lang_names = {
        "en-US": "English",
        "hi-IN": "Hindi",
        "te-IN": "Telugu",
        "bn-IN": "Bengali",
        "es-ES": "Spanish",
        "fr-FR": "Français",
        "zh-CN": "Chinese (Mandarin)",
        "ja-JP": "Japanese",
        "ar-SA": "Arabic",
    }
    lang_name = lang_names.get(lang_header, "English")
    instruction_message = f"[System directive: You must respond in {lang_name} language] {request.message}"
    
    async def event_generator():
        import json
        full_response = []
        try:
            async for chunk in ai_engine.stream_response(
                user_id=str(request.user_id),
                user_message=instruction_message,
                avatar=avatar_param,
                session_id=request.session_id,
                language=request.language,
            ):
                full_response.append(chunk)
                yield f"data: {json.dumps(chunk)}\n\n"
        except Exception as e:
            logger.error(f"Stream generation error: {str(e)}")
            yield "data: [ERROR]\n\n"
        finally:
            yield "data: [DONE]\n\n"
            
            # Post-stream background db write
            full_response_text = "".join(full_response)
            if full_response_text:
                from app.services.chat_service import save_conversation_bg
                prompt = await ai_engine.prompt_builder.build_prompt(
                    user_id=str(request.user_id),
                    user_message=instruction_message,
                    avatar=avatar_param,
                    conversation_history=None, # System context doesn't need historical formatting
                    language=request.language,
                )
                asyncio.create_task(
                    save_conversation_bg(
                        user_id=request.user_id,
                        conversation_id=uuid4(),
                        user_message=request.message,
                        ai_response_text=full_response_text,
                        prompt=prompt,
                        provider="groq",
                        model="llama-3.1-8b-instant",
                        latency=0.5,
                        tokens_used=0,
                        session_id=request.session_id,
                    )
                )

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@router.get(
    "/history/{user_id}",
    response_model=ConversationHistoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get conversation history for a user",
    description="Retrieves paginated conversation history for a specific user, sorted by newest first. Requires ownership validation.",
    responses={
        200: {"description": "Successful retrieval of conversation history"},
        400: {"description": "Invalid UUID or pagination parameters"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — You can only access your own history"},
        404: {"description": "User not found"},
        500: {"description": "Database error"},
    },
)
async def get_history(
    user_id: str,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    limit: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
):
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
        
        # Enforce ownership check
        if current_user.id != user_uuid:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this history.",
            )
        
        logger.info(f"Fetching history for user {user_id}, page {page}, limit {limit}")
        
        # Get history through service layer
        history = await get_user_history(session, user_uuid, page, limit)
        
        logger.info(f"Successfully retrieved history for user {user_id}")
        return history
        
    except HTTPException:
        raise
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
    description="Retrieves a single conversation by its ID. Requires ownership validation.",
    responses={
        200: {"description": "Successful retrieval of conversation"},
        400: {"description": "Invalid UUID format"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — You can only access your own conversations"},
        404: {"description": "Conversation not found"},
        500: {"description": "Database error"},
    },
)
async def get_conversation(
    conversation_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
):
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
        
        # Load conversation first to check ownership
        from app.models.conversation import Conversation
        from sqlalchemy import select
        result = await session.execute(select(Conversation).where(Conversation.id == conv_uuid))
        conversation_obj = result.scalar_one_or_none()
        if conversation_obj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Conversation {conversation_id} not found.",
            )
        if conversation_obj.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this conversation.",
            )
            
        logger.info(f"Fetching conversation {conversation_id}")
        
        # Get conversation through service layer
        conversation = await get_conversation_by_id(session, conv_uuid)
        
        logger.info(f"Successfully retrieved conversation {conversation_id}")
        return conversation
        
    except HTTPException:
        raise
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
    description="Deletes a single conversation by its ID. Requires ownership validation.",
    responses={
        400: {"description": "Invalid UUID format"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — You can only delete your own conversations"},
        404: {"description": "Conversation not found"},
        500: {"description": "Database error"},
    },
)
async def delete_single_conversation(
    conversation_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
):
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
        
        # Load conversation first to check ownership
        from app.models.conversation import Conversation
        from sqlalchemy import select
        result = await session.execute(select(Conversation).where(Conversation.id == conv_uuid))
        conversation_obj = result.scalar_one_or_none()
        if conversation_obj is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Conversation {conversation_id} not found.",
            )
        if conversation_obj.user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to delete this conversation.",
            )
            
        logger.info(f"Deleting conversation {conversation_id}")
        
        # Delete conversation through service layer
        await delete_conversation(session, conv_uuid)
        
        logger.info(f"Successfully deleted conversation {conversation_id}")
        return None
        
    except HTTPException:
        raise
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
    description="Deletes all conversations for a specific user and returns the count of deleted conversations. Requires ownership validation.",
    responses={
        200: {"description": "Conversations deleted successfully"},
        400: {"description": "Invalid UUID format"},
        401: {"description": "Not authenticated"},
        403: {"description": "Forbidden — You can only delete your own history"},
        404: {"description": "User not found"},
        500: {"description": "Database error"},
    },
)
async def delete_all_history(
    user_id: str,
    session: AsyncSession = Depends(get_db_session),
    current_user=Depends(get_current_active_user),
):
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
        
        # Enforce ownership check
        if current_user.id != user_uuid:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to delete this history.",
            )
            
        logger.info(f"Deleting all conversations for user {user_id}")
        
        # Delete history through service layer
        result = await delete_user_history(session, user_uuid)
        
        logger.info(f"Successfully deleted {result.deleted_count} conversations for user {user_id}")
        return result
        
    except HTTPException:
        raise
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
        
        # Ensure user exists for demo / public access
        from app.models.user import User
        from app.models.enums import UserRole
        from app.utils.security import hash_password
        
        user_check = await session.get(User, request.user_id)
        if user_check is None:
            logger.info(f"User {request.user_id} not found in database. Provisioning demo user profile.")
            user_check = User(
                id=request.user_id,
                full_name="Demo User",
                email="demo@example.com",
                password_hash=hash_password("DemoPassword123!"),
                role=UserRole.STUDENT,
            )
            session.add(user_check)
            await session.flush()
        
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
                    max_tokens=1024,
                    avatar=request.avatar or "aria",
                    language=request.language,
                    tone=request.tone,
                    customPrompt=request.customPrompt,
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


# ---------------------------------------------------------------------------
# Frontend compatibility routes (unauthenticated)
# ---------------------------------------------------------------------------

@router.get(
    "/messages/{session_id}",
    response_model=list[ChatMessageCompatResponse],
    status_code=status.HTTP_200_OK,
    summary="Get message history for a session (Frontend Compatibility)",
    description="Retrieves a flat list of messages for a session. Anonymous access allowed for demo.",
    responses={
        200: {"description": "List of messages retrieved successfully"},
        400: {"description": "Invalid UUID format"},
        500: {"description": "Database or server error"},
    },
)
async def get_messages_compat(
    session_id: str,
    session: AsyncSession = Depends(get_db_session),
) -> list[ChatMessageCompatResponse]:
    try:
        logger.info(f"Compat: Fetching messages for session {session_id}")
        try:
            session_uuid = UUID(session_id)
        except ValueError:
            logger.warning(f"Compat: Invalid UUID format {session_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid session_id format. Must be a valid UUID.",
            )
        
        from app.repositories.chat_message import ChatMessageRepository
        messages, _ = await ChatMessageRepository.list_for_session(
            session, session_uuid, page=1, page_size=100
        )
        
        return [
            ChatMessageCompatResponse(
                id=m.id,
                session_id=m.session_id,
                sender=m.sender,
                message=m.message,
                response_time=m.response_time,
                created_at=m.timestamp,
            )
            for m in messages
        ]
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Compat: Error fetching messages for {session_id}: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while fetching messages.",
        )


@router.post(
    "/messages",
    response_model=ChatMessageCompatResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Save a message to a session (Frontend Compatibility)",
    description="Saves a new chat message to a session. Creates session dynamically if missing.",
    responses={
        201: {"description": "Message saved successfully"},
        400: {"description": "Invalid input parameters"},
        500: {"description": "Database or server error"},
    },
)
async def save_message_compat(
    payload: CompatMessageSaveRequest,
    session: AsyncSession = Depends(get_db_session),
) -> ChatMessageCompatResponse:
    try:
        logger.info(f"Compat: Saving message to session {payload.session_id}")
        from app.repositories.chat_session import ChatSessionRepository
        from app.repositories.chat_message import ChatMessageRepository
        from app.models.chat_session import ChatSession
        from sqlalchemy import select
        
        # Check if session exists
        chat_session = await ChatSessionRepository.get_by_id(session, payload.session_id)
        if chat_session is None:
            logger.info(f"Compat: Session {payload.session_id} not found. Provisioning dummy session.")
            from app.models.user import User
            from app.models.enums import UserRole
            from app.utils.security import hash_password
            
            user_query = select(User)
            user_res = await session.execute(user_query)
            user = user_res.scalars().first()
            if user is None:
                user = User(
                    id=UUID("20260000-0000-4000-8000-000000000000"),
                    full_name="Demo User",
                    email="demo@example.com",
                    password_hash=hash_password("DemoPassword123!"),
                    role=UserRole.STUDENT,
                )
                session.add(user)
                await session.flush()
            
            chat_session = ChatSession(
                id=payload.session_id,
                user_id=user.id,
                session_title="Demo Session",
            )
            session.add(chat_session)
            await session.flush()
        
        # Save message
        msg = await ChatMessageRepository.save(
            session,
            session_id=payload.session_id,
            sender=payload.sender,
            message=payload.message,
        )
        await session.commit()
        await session.refresh(msg)
        
        logger.info(f"Compat: Message {msg.id} saved successfully to session {payload.session_id}")
        return ChatMessageCompatResponse(
            id=msg.id,
            session_id=msg.session_id,
            sender=msg.sender,
            message=msg.message,
            response_time=msg.response_time,
            created_at=msg.timestamp,
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Compat: Error saving message to session {payload.session_id}: {str(e)}", exc_info=True)
        await session.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred while saving the message.",
        )
