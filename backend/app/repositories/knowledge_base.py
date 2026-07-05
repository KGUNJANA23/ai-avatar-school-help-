from app.models.knowledge_base import KnowledgeBase
from app.repositories.base import AsyncRepository


class KnowledgeBaseRepository(AsyncRepository[KnowledgeBase]):
    model = KnowledgeBase
    searchable_fields = ("category", "title", "content")
