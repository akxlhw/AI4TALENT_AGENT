"""
Recruitment Router
Phase: 0 — Health check + Hermes connectivity + basic task skeleton
"""

import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, Depends

from app.models.task import TaskCreate, TaskResponse, TaskStatus
from app.services.hermes_caller import HermesCaller, get_hermes_caller
from app.services.redis_store import RedisStore, get_redis_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/recruit", tags=["recruit"])


@router.get("/health")
async def health_check(
    store: RedisStore = Depends(get_redis_store),
    hermes: HermesCaller = Depends(get_hermes_caller),
) -> dict:
    """
    Health check endpoint.
    Returns status, Redis connectivity, and Hermes API Server connectivity.
    """
    redis_ok = await store.ping()
    hermes_health = await hermes.health_check()
    hermes_ok = hermes_health.get("status") == "ok"

    status = "ok" if (redis_ok and hermes_ok) else "degraded"
    logger.info(
        "Health check: %s (redis=%s, hermes=%s)",
        status, redis_ok, hermes_ok,
    )
    return {
        "status": status,
        "redis": "connected" if redis_ok else "disconnected",
        "hermes": hermes_health,
    }


@router.post("/start", response_model=TaskResponse)
async def start_recruitment(
    task: TaskCreate,
    store: RedisStore = Depends(get_redis_store),
) -> TaskResponse:
    """
    Start a new recruitment task.
    Phase 0: Creates task record in Redis, returns immediately.
    """
    task_id = str(uuid.uuid4())
    now = datetime.utcnow()

    await store.hset(
        f"task:{task_id}",
        {
            "task_id": task_id,
            "status": TaskStatus.PENDING.value,
            "demand": task.demand,
            "created_at": now.isoformat(),
            "updated_at": now.isoformat(),
        },
    )

    logger.info("Task %s created for demand: %s", task_id, task.demand)

    return TaskResponse(
        task_id=task_id,
        status=TaskStatus.PENDING,
        created_at=now,
        message="Task accepted. Connect to SSE stream for progress.",
    )


@router.post("/hermes-echo")
async def hermes_echo(
    message: str = "Hello from AI4TALENTS",
    hermes: HermesCaller = Depends(get_hermes_caller),
) -> dict:
    """
    Phase 0 validation: send a simple chat completion to Hermes API Server.
    Returns the model's echo response.
    """
    try:
        result = await hermes.chat_completions(
            messages=[
                {"role": "system", "content": "You are a helpful assistant. Echo the user's message."},
                {"role": "user", "content": message},
            ],
        )
        logger.info("Hermes echo response: %s", result)
        return {"status": "ok", "hermes_response": result}
    except Exception as exc:
        logger.error("Hermes echo failed: %s", exc)
        return {"status": "error", "detail": str(exc)}
