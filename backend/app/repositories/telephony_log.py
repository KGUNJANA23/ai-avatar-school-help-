from app.models.telephony_log import TelephonyLog
from app.repositories.base import AsyncRepository


class TelephonyLogRepository(AsyncRepository[TelephonyLog]):
    model = TelephonyLog
    searchable_fields = ("caller_number", "call_status")
