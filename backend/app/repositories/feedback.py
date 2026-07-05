from app.models.feedback import Feedback
from app.repositories.base import AsyncRepository


class FeedbackRepository(AsyncRepository[Feedback]):
    model = Feedback
    searchable_fields = ("comment",)
