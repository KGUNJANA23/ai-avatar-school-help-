from contextlib import asynccontextmanager
import logging

# Entrypoint for FastAPI Application
from fastapi import FastAPI

from app.api.v1.api import api_router
from app.api.v1.health import router as health_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.database.database import dispose_database, get_database_resources, init_database
from app.middleware.cors import configure_cors
from app.middleware.request_logging import RequestLoggingMiddleware

settings = get_settings()
configure_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine, _ = get_database_resources()
    if engine is not None:
        logger.info("Initializing database schema")
        await init_database(engine)
    yield
    if engine is not None:
        await dispose_database(engine)


app = FastAPI(
    title=settings.swagger_title,
    description=settings.swagger_description,
    version=settings.swagger_version,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    lifespan=lifespan,
)

configure_cors(app, settings)
app.add_middleware(RequestLoggingMiddleware)
app.include_router(health_router)
app.include_router(api_router, prefix=settings.api_v1_prefix)
