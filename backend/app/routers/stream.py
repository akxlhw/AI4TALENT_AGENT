"""
SSE Stream Router
Phase: 0 — test-events endpoint for skeleton validation
"""

import asyncio
import logging

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.models.message import MessageType, SSEMessage

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/recruit", tags=["stream"])


async def _test_event_generator(task_id: str = "test"):
    """Generate 3 test SSE messages + heartbeats."""
    messages = [
        SSEMessage(type=MessageType.STATUS, task_id=task_id, message="Agent starting..."),
        SSEMessage(type=MessageType.PROGRESS, task_id=task_id, data={"step": 1, "total": 3}, message="Step 1/3 complete"),
        SSEMessage(type=MessageType.PROGRESS, task_id=task_id, data={"step": 2, "total": 3}, message="Step 2/3 complete"),
        SSEMessage(type=MessageType.RESULT, task_id=task_id, data={"step": 3, "total": 3}, message="All steps completed"),
    ]

    for msg in messages:
        yield f"data: {msg.to_sse_json()}\n\n"
        await asyncio.sleep(1)

    # Heartbeat every 10s to keep connection alive (Phase 0: send 2 then close)
    for _ in range(2):
        heartbeat = SSEMessage(type=MessageType.HEARTBEAT, task_id=task_id, message="ping")
        yield f"data: {heartbeat.to_sse_json()}\n\n"
        await asyncio.sleep(10)


@router.get("/test-events")
async def test_events():
    """
    SSE test endpoint.
    Returns 3 progress messages followed by heartbeats.
    """
    logger.info("SSE test-events connection opened")
    return StreamingResponse(
        _test_event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
