from fastapi import APIRouter
from app.api.v1.telephony.routes import router as telephony_router

router = APIRouter(prefix="/telephony", tags=["telephony"])
router.include_router(telephony_router)
