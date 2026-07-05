from app.models.chat_session import ChatSession
from app.repositories.base import AsyncRepository


class ChatSessionRepository(AsyncRepository[ChatSession]):
    model = ChatSession
    searchable_fields = ("session_title",)
