from datetime import datetime
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, HttpUrl


class TaskStatus(str, Enum):
    """Task processing status."""
    PENDING = "pending"
    DOWNLOADING = "downloading"
    TRANSCRIBING = "transcribing"
    SUMMARIZING = "summarizing"
    COMPLETED = "completed"
    FAILED = "failed"


class SummaryRequest(BaseModel):
    """Request model for video summarization."""
    url: HttpUrl
    summary_type: str = "comprehensive"  # comprehensive, bullet_points, key_points
    max_length: int = 500
    language: Optional[str] = None


class SummaryResponse(BaseModel):
    """Response model for video summarization."""
    task_id: str
    status: TaskStatus
    url: str
    title: Optional[str] = None
    duration: Optional[int] = None
    summary: Optional[str] = None
    key_points: Optional[List[str]] = None
    transcript: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    error: Optional[str] = None


class TaskStatusResponse(BaseModel):
    """Response model for task status."""
    task_id: str
    status: TaskStatus
    progress: float = 0.0
    message: str = ""
    created_at: datetime
    estimated_completion: Optional[datetime] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str
    timestamp: datetime
    version: str = "1.0.0"
    services: dict 