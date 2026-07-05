from app.models.avatar_log import AvatarLog
from app.repositories.base import AsyncRepository


class AvatarLogRepository(AsyncRepository[AvatarLog]):
    model = AvatarLog
    searchable_fields = ("avatar_state", "generated_voice")
