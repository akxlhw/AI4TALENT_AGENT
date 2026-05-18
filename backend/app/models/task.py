"""
Task State Machine Models
Phase: 0 — Basic skeleton, states will expand in Phase 1+
"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class TaskStatus(str, Enum):
    """Task lifecycle states."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class TaskBase(BaseModel):
    """Shared task fields."""
    demand: str = Field(description="User recruitment demand text")
    session_id: str | None = Field(default=None, description="Redis session key for resume")


class TaskCreate(TaskBase):
    """POST /api/v1/agent/recruit/start request body."""
    pass


class TaskResponse(BaseModel):
    """Task status response."""
    task_id: str
    status: TaskStatus
    created_at: datetime
    updated_at: datetime | None = None
    message: str = ""
