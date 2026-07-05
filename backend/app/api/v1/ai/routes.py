from __future__ import annotations

import logging
from typing import Dict, Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db_session
from app.ai.provider import get_ai_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["ai"])


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Check AI provider health",
    description="Returns the health status of the current AI provider including status, model, and average response time.",
    responses={
        200: {"description": "Health check successful"},
        500: {"description": "Health check failed"},
    },
)
async def health_check(
    session: AsyncSession = Depends(get_db_session),
):
    """
    GET /ai/health endpoint
    
    Checks the health of the current AI provider.
    
    Args:
        session: Database session
        
    Returns:
        Dict with provider health information
        
    Raises:
        HTTPException 500: If health check fails
    """
    try:
        logger.info("Performing AI provider health check")
        
        # Get AI Engine
        ai_engine = get_ai_engine(session)
        
        # Perform health check
        health_status = await ai_engine.health_check()
        
        logger.info(f"Health check completed: {health_status.status}")
        
        return {
            "provider": health_status.provider,
            "status": health_status.status,
            "model": health_status.model,
            "average_response_time": health_status.average_response_time,
            "error_message": health_status.error_message,
        }
        
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Health check failed: {str(e)}",
        )
