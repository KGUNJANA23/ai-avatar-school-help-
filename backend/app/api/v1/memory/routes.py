from __future__ import annotations

import logging
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.models.enums import MemoryCategory, MemoryImportance
from app.schemas.memory import (
    MemoryCreate,
    MemoryUpdate,
    MemoryResponse,
    MemoryListResponse,
    DeleteMemoriesResponse,
    UserContextResponse,
)
from app.services.memory_service import (
    DatabaseError,
    NotFoundError,
    ValidationError,
    build_user_context,
    create_memory,
    delete_memory,
    delete_user_memories,
    extract_memory_from_chat,
    get_memory_by_id,
    get_user_memories,
    update_memory,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/memory", tags=["memory"])


@router.post(
    "/",
    response_model=MemoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new memory",
    description="Creates a new memory for a user with the specified category and importance.",
    responses={
        201: {"description": "Memory created successfully", "model": MemoryResponse},
        400: {"description": "Invalid request data"},
        404: {"description": "User not found"},
        500: {"description": "Database error"},
    },
)
async def create_memory_endpoint(
    request: MemoryCreate,
    session: AsyncSession = Depends(get_db_session),
):
    """
    POST /memory endpoint
    
    Creates a new memory for a user.
    
    Args:
        request: MemoryCreate with user_id, title, content, category, importance
        session: Database session
        
    Returns:
        MemoryResponse with created memory details
        
    Raises:
        HTTPException 400: If validation fails
        HTTPException 404: If user not found
        HTTPException 500: If database operation fails
    """
    try:
        logger.info(f"Creating memory for user {request.user_id}")
        
        memory = await create_memory(session, request)
        
        logger.info(f"Memory created successfully: {memory.id}")
        return memory
        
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
            detail="Failed to create memory. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in create_memory endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.get(
    "/{user_id}",
    response_model=MemoryListResponse,
    status_code=status.HTTP_200_OK,
    summary="Get all memories for a user",
    description="Retrieves paginated memories for a user with optional filtering by category and importance.",
    responses={
        200: {"description": "Memories retrieved successfully", "model": MemoryListResponse},
        400: {"description": "Invalid UUID or pagination parameters"},
        404: {"description": "User not found"},
        500: {"description": "Database error"},
    },
)
async def get_user_memories_endpoint(
    user_id: str,
    page: int = Query(1, ge=1, description="Page number (1-indexed)"),
    limit: int = Query(20, ge=1, le=100, description="Items per page (max 100)"),
    category: Optional[MemoryCategory] = Query(None, description="Filter by category"),
    importance: Optional[MemoryImportance] = Query(None, description="Filter by importance"),
    session: AsyncSession = Depends(get_db_session),
):
    """
    GET /memory/{user_id} endpoint
    
    Retrieves paginated memories for a user with optional filtering.
    
    Args:
        user_id: User ID (UUID string)
        page: Page number (default 1, min 1)
        limit: Items per page (default 20, min 1, max 100)
        category: Optional category filter
        importance: Optional importance filter
        session: Database session
        
    Returns:
        MemoryListResponse with paginated memories
        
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
        
        logger.info(f"Fetching memories for user {user_id}, page {page}, limit {limit}")
        
        memories = await get_user_memories(
            session,
            user_uuid,
            page,
            limit,
            category,
            importance,
        )
        
        logger.info(f"Memories retrieved successfully for user {user_id}")
        return memories
        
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
            detail="Failed to retrieve memories. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_user_memories endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.get(
    "/single/{memory_id}",
    response_model=MemoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a single memory",
    description="Retrieves a single memory by its ID.",
    responses={
        200: {"description": "Memory retrieved successfully", "model": MemoryResponse},
        400: {"description": "Invalid UUID format"},
        404: {"description": "Memory not found"},
        500: {"description": "Database error"},
    },
)
async def get_memory_endpoint(
    memory_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """
    GET /memory/single/{memory_id} endpoint
    
    Retrieves a single memory by ID.
    
    Args:
        memory_id: Memory ID (UUID string)
        session: Database session
        
    Returns:
        MemoryResponse with memory details
        
    Raises:
        HTTPException 400: If UUID is invalid
        HTTPException 404: If memory is not found
        HTTPException 500: If database operation fails
    """
    try:
        # Validate UUID
        try:
            mem_uuid = UUID(memory_id)
        except ValueError:
            logger.warning(f"Invalid UUID format: {memory_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid memory_id format. Must be a valid UUID.",
            )
        
        logger.info(f"Fetching memory {memory_id}")
        
        memory = await get_memory_by_id(session, mem_uuid)
        
        logger.info(f"Memory retrieved successfully: {memory_id}")
        return memory
        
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
            detail="Failed to retrieve memory. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in get_memory endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.put(
    "/{memory_id}",
    response_model=MemoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a memory",
    description="Updates an existing memory by its ID.",
    responses={
        200: {"description": "Memory updated successfully", "model": MemoryResponse},
        400: {"description": "Invalid UUID or request data"},
        404: {"description": "Memory not found"},
        500: {"description": "Database error"},
    },
)
async def update_memory_endpoint(
    memory_id: str,
    request: MemoryUpdate,
    session: AsyncSession = Depends(get_db_session),
):
    """
    PUT /memory/{memory_id} endpoint
    
    Updates an existing memory by ID.
    
    Args:
        memory_id: Memory ID (UUID string)
        request: MemoryUpdate with optional fields to update
        session: Database session
        
    Returns:
        MemoryResponse with updated memory details
        
    Raises:
        HTTPException 400: If UUID is invalid
        HTTPException 404: If memory is not found
        HTTPException 500: If database operation fails
    """
    try:
        # Validate UUID
        try:
            mem_uuid = UUID(memory_id)
        except ValueError:
            logger.warning(f"Invalid UUID format: {memory_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid memory_id format. Must be a valid UUID.",
            )
        
        logger.info(f"Updating memory {memory_id}")
        
        memory = await update_memory(session, mem_uuid, request)
        
        logger.info(f"Memory updated successfully: {memory_id}")
        return memory
        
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
            detail="Failed to update memory. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in update_memory endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.delete(
    "/{memory_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a memory",
    description="Deletes a single memory by its ID.",
    responses={
        204: {"description": "Memory deleted successfully"},
        400: {"description": "Invalid UUID format"},
        404: {"description": "Memory not found"},
        500: {"description": "Database error"},
    },
)
async def delete_memory_endpoint(
    memory_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """
    DELETE /memory/{memory_id} endpoint
    
    Deletes a single memory by ID.
    
    Args:
        memory_id: Memory ID (UUID string)
        session: Database session
        
    Returns:
        204 No Content on success
        
    Raises:
        HTTPException 400: If UUID is invalid
        HTTPException 404: If memory is not found
        HTTPException 500: If database operation fails
    """
    try:
        # Validate UUID
        try:
            mem_uuid = UUID(memory_id)
        except ValueError:
            logger.warning(f"Invalid UUID format: {memory_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid memory_id format. Must be a valid UUID.",
            )
        
        logger.info(f"Deleting memory {memory_id}")
        
        await delete_memory(session, mem_uuid)
        
        logger.info(f"Memory deleted successfully: {memory_id}")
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
            detail="Failed to delete memory. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in delete_memory endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.delete(
    "/user/{user_id}",
    response_model=DeleteMemoriesResponse,
    status_code=status.HTTP_200_OK,
    summary="Delete all memories for a user",
    description="Deletes all memories for a specific user and returns the count of deleted memories.",
    responses={
        200: {"description": "Memories deleted successfully", "model": DeleteMemoriesResponse},
        400: {"description": "Invalid UUID format"},
        404: {"description": "User not found"},
        500: {"description": "Database error"},
    },
)
async def delete_user_memories_endpoint(
    user_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """
    DELETE /memory/user/{user_id} endpoint
    
    Deletes all memories for a user.
    
    Args:
        user_id: User ID (UUID string)
        session: Database session
        
    Returns:
        DeleteMemoriesResponse with count of deleted memories
        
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
        
        logger.info(f"Deleting all memories for user {user_id}")
        
        result = await delete_user_memories(session, user_uuid)
        
        logger.info(f"Deleted {result.deleted_count} memories for user {user_id}")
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
            detail="Failed to delete memories. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in delete_user_memories endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.get(
    "/context/{user_id}",
    response_model=UserContextResponse,
    status_code=status.HTTP_200_OK,
    summary="Build user context for AI",
    description="Builds a formatted context string combining recent conversations and important memories for AI processing.",
    responses={
        200: {"description": "Context built successfully", "model": UserContextResponse},
        400: {"description": "Invalid UUID format"},
        404: {"description": "User not found"},
        500: {"description": "Database error"},
    },
)
async def build_context_endpoint(
    user_id: str,
    session: AsyncSession = Depends(get_db_session),
):
    """
    GET /memory/context/{user_id} endpoint
    
    Builds user context for AI by combining recent conversations and important memories.
    
    Args:
        user_id: User ID (UUID string)
        session: Database session
        
    Returns:
        UserContextResponse with formatted context string
        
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
        
        logger.info(f"Building context for user {user_id}")
        
        context = await build_user_context(session, user_uuid)
        
        logger.info(f"Context built successfully for user {user_id}")
        return context
        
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
            detail="Failed to build context. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in build_context endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )


@router.post(
    "/extract/{user_id}",
    response_model=MemoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Extract memory from chat message",
    description="Automatically extracts and creates or updates a memory from a user message using rule-based patterns.",
    responses={
        201: {"description": "Memory extracted and created/updated", "model": MemoryResponse},
        400: {"description": "Invalid UUID or no memory pattern matched"},
        404: {"description": "User not found"},
        500: {"description": "Database error"},
    },
)
async def extract_memory_endpoint(
    user_id: str,
    message: str = Query(..., description="User message to analyze for memory extraction"),
    session: AsyncSession = Depends(get_db_session),
):
    """
    POST /memory/extract/{user_id} endpoint
    
    Extracts memory from user message using rule-based patterns.
    Updates existing memory if similar content exists, otherwise creates new.
    
    Args:
        user_id: User ID (UUID string)
        message: User message to analyze
        session: Database session
        
    Returns:
        MemoryResponse if memory extracted/updated, else 400 if no pattern matched
        
    Raises:
        HTTPException 400: If UUID is invalid or no pattern matched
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
        
        logger.info(f"Extracting memory from message for user {user_id}")
        
        memory = await extract_memory_from_chat(session, user_uuid, message)
        
        if memory is None:
            logger.info(f"No memory pattern matched in message")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No memory pattern matched in the message.",
            )
        
        logger.info(f"Memory extracted successfully: {memory.id}")
        return memory
        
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
            detail="Failed to extract memory. Please try again later.",
        )
    except Exception as e:
        logger.error(f"Unexpected error in extract_memory endpoint: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred. Please try again later.",
        )
