from enum import IntEnum, Enum
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field
import uuid
import time

class TaskPriority(IntEnum):
    CRITICAL = 0   # Immediate Voice Commands, Security Alerts
    HIGH = 1       # Foreground Tasks, UI Interactions
    NORMAL = 2     # Standard processing
    LOW = 3        # Background tasks, DB cleanup
    BACKGROUND = 4 # Indexing, heavy summarization

class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRIED = "retried"

class Task(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    source: str
    action: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    priority: TaskPriority = TaskPriority.NORMAL
    status: TaskStatus = TaskStatus.PENDING
    created_at: float = Field(default_factory=time.time)
    retries: int = 0
    max_retries: int = 3
    result: Optional[Any] = None
    error: Optional[str] = None

    class Config:
        arbitrary_types_allowed = True

    def __lt__(self, other):
        # Priority Queue uses this: lower priority value means higher urgency.
        if self.priority == other.priority:
            return self.created_at < other.created_at
        return self.priority < other.priority
