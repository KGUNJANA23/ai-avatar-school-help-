from fastapi import APIRouter

from app.api.v1.auth.routes import router as auth_router
from app.api.v1.users.routes import router as users_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.ai import router as ai_router
from app.api.v1.ai.voice import router as voice_router
from app.api.v1.avatar import router as avatar_router
from app.api.v1.chat import router as chat_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.telephony import router as telephony_router
from app.api.v1.memory import router as memory_router
from app.api.v1.integrations.routes import router as integrations_router
from app.api.v1.prompts.routes import router as prompts_router

api_router = APIRouter()

api_router.include_router(chat_router)
api_router.include_router(knowledge_router)
api_router.include_router(analytics_router)
api_router.include_router(telephony_router)
api_router.include_router(avatar_router)
api_router.include_router(memory_router)
api_router.include_router(ai_router)
api_router.include_router(voice_router)
api_router.include_router(auth_router)
api_router.include_router(users_router)
api_router.include_router(integrations_router)
api_router.include_router(prompts_router)