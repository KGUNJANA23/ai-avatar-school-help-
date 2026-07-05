from app.models.system_log import SystemLog
from app.repositories.base import AsyncRepository


class SystemLogRepository(AsyncRepository[SystemLog]):
    model = SystemLog
    searchable_fields = ("log_level", "module", "message")
