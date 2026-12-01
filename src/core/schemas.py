"""Data models for AI Operations Center (Day 64: Task model)."""
from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class TaskCategory(str, Enum):
    REPORTING = "Reporting"
    CRM = "CRM"
    EMAIL = "Email"
    SCHEDULING = "Scheduling"
    ANALYSIS = "Analysis"


class TaskPriority(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


class TaskStatus(str, Enum):
    PENDING = "Pending"
    IN_PROGRESS = "In Progress"
    COMPLETED = "Completed"
    OVERDUE = "Overdue"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class TaskCreate(BaseModel):
    """What a user (or workflow) provides to create a task."""

    title: str = Field(..., min_length=3, max_length=200)
    category: TaskCategory
    priority: TaskPriority = TaskPriority.MEDIUM

    @field_validator("title")
    @classmethod
    def _clean_title(cls, value: str) -> str:
        value = " ".join(value.split())  # trim + collapse extra spaces
        if len(value) < 3:
            raise ValueError("title must have at least 3 characters")
        return value


class Task(TaskCreate):
    """A stored task. `id` is None until the database assigns one."""

    id: Optional[int] = None
    status: TaskStatus = TaskStatus.PENDING
    created_at: datetime = Field(default_factory=_utc_now)

    @property
    def is_open(self) -> bool:
        return self.status != TaskStatus.COMPLETED
