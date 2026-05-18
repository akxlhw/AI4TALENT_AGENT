"""
Chat Router — Agent Dialog SSE Stream
Phase: 0 Extension — Streaming chat demo with Hermes
"""

import json
import logging

from fastapi import APIRouter, Depends, Form
from fastapi.responses import StreamingResponse

from app.services.hermes_caller import HermesCaller, get_hermes_caller

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/stream")
async def chat_stream(
    message: str = Form(...),
    hermes: HermesCaller = Depends(get_hermes_caller),
):
    """
    Stream Hermes chat completions via SSE.
    Frontend sends message via POST, receives streaming response.
    """
    logger.info("Chat stream started for message: %s", message)

    async def event_generator():
        try:
            async for chunk in hermes.chat_completions_stream(
                messages=[{"role": "user", "content": message}],
            ):
                # Parse OpenAI stream chunk to extract content delta
                try:
                    data = json.loads(chunk)
                    delta = data.get("choices", [{}])[0].get("delta", {}).get("content", "")
                    if delta:
                        yield f"data: {json.dumps({'type': 'delta', 'content': delta})}\n\n"
                except (json.JSONDecodeError, IndexError, KeyError):
                    # Forward raw chunk if parsing fails
                    yield f"data: {json.dumps({'type': 'raw', 'content': chunk})}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as exc:
            logger.error("Chat stream error: %s", exc)
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
