from fastapi import APIRouter
from app.api.v1.analytics.routes import router as analytics_router

router = APIRouter(prefix="/analytics", tags=["analytics"])
router.include_router(analytics_router)
