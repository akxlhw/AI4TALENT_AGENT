"""
FastAPI Application Entry Point
Phase: 0 — Register routers, CORS, lifespan management
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.routers import chat, recruit, stream
from app.services.hermes_caller import get_hermes_caller
from app.services.redis_store import RedisStore, get_redis_store

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: connect Redis & Hermes on startup."""
    logger.info("Starting up %s v%s", settings.APP_NAME, settings.APP_VERSION)

    store = await get_redis_store()
    if await store.ping():
        logger.info("Redis connected")
    else:
        logger.warning("Redis unavailable — running in degraded mode")

    hermes = await get_hermes_caller()
    hermes_health = await hermes.health_check()
    if hermes_health.get("status") == "ok":
        logger.info("Hermes API Server connected at %s", settings.HERMES_API_BASE_URL)
    else:
        logger.warning(
            "Hermes API Server unreachable at %s — ensure `hermes gateway start` is running (API_SERVER_ENABLED=true in ~/.hermes/.env)",
            settings.HERMES_API_BASE_URL,
        )

    yield

    logger.info("Shutting down")
    await store.disconnect()
    await hermes.close()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers with /api/v1/agent prefix
app.include_router(recruit.router, prefix="/api/v1/agent")
app.include_router(stream.router, prefix="/api/v1/agent")
app.include_router(chat.router, prefix="/api/v1/agent")

logger.info("Routers registered under /api/v1/agent/*")
