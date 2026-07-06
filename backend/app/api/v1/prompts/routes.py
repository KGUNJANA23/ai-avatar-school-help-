from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_db_session
from app.schemas.common import SchemaBase
from app.ai.provider import get_ai_engine
from typing import Dict, Any

router = APIRouter(prefix="/prompts", tags=["prompts"])


class PromptTestRequest(SchemaBase):
    system_prompt: str
    user_message: str
    temperature: float = 0.7
    max_tokens: int = 250


class PromptTestResponse(SchemaBase):
    response: str


# Keep track of custom prompts in memory for the demo
CUSTOM_PROMPTS = {}


@router.get("")
async def get_prompts(db: AsyncSession = Depends(get_db_session)):
    return CUSTOM_PROMPTS


@router.put("/{id}")
async def update_prompt(id: str, payload: Dict[str, Any], db: AsyncSession = Depends(get_db_session)):
    CUSTOM_PROMPTS[id] = payload
    return {"message": "Prompt updated successfully"}


@router.post("/{id}/test", response_model=PromptTestResponse)
async def test_prompt(id: str, payload: PromptTestRequest, db: AsyncSession = Depends(get_db_session)):
    try:
        ai_engine = get_ai_engine(db)
        
        # Build prompt using the SYSTEM/USER markers expected by GroqProvider
        prompt_str = f"SYSTEM:\n{payload.system_prompt}\nUSER MESSAGE:\n{payload.user_message}"
        
        # Generate response using Groq
        ai_response = await ai_engine.provider.generate_response(
            prompt=prompt_str,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens
        )
        
        return PromptTestResponse(response=ai_response.text)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to test prompt: {str(e)}"
        )
