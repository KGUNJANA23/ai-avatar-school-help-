from app.models.chat_message import ChatMessage
from app.repositories.base import AsyncRepository


class ChatMessageRepository(AsyncRepository[ChatMessage]):
    model = ChatMessage
    searchable_fields = ("message",)
