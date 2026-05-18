"""
SSE / WebSocket Message Protocol Models
Phase: 0 — Protocol definition for real-time progress streaming
"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class MessageType(str, Enum):
    """Message types for SSE stream."""
    HEARTBEAT = "heartbeat"
    STATUS = "status"
    PROGRESS = "progress"
    RESULT = "result"
    ERROR = "error"
    HITL = "hitl"  # Human-in-the-loop pause


class SSEMessage(BaseModel):
    """Standard SSE payload."""
    type: MessageType
    task_id: str | None = None
    data: dict = Field(default_factory=dict)
    message: str = ""
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    def to_sse_json(self) -> str:
        return self.model_dump_json()
