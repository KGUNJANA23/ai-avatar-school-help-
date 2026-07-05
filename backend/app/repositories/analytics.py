from app.models.analytics import Analytics
from app.repositories.base import AsyncRepository


class AnalyticsRepository(AsyncRepository[Analytics]):
    model = Analytics
    searchable_fields = ("query_category",)
