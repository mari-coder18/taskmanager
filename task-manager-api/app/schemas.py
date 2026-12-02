from datetime import date, datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field

from .models import TaskPriority, TaskStatus


class SortField(str, Enum):
    """Prefix a field with '-' for descending order."""

    created_at = "created_at"
    created_at_desc = "-created_at"
    due_date = "due_date"
    due_date_desc = "-due_date"
    priority = "priority"
    priority_desc = "-priority"
    title = "title"
    title_desc = "-title"


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200, examples=["Write README"])
    description: str | None = Field(default=None, max_length=5000)
    priority: TaskPriority = TaskPriority.medium
    due_date: date | None = None


class TaskUpdate(BaseModel):
    """All fields optional: only the fields you send are changed."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    status: TaskStatus | None = None
    priority: TaskPriority | None = None
    due_date: date | None = None


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str | None
    status: TaskStatus
    priority: TaskPriority
    due_date: date | None
    created_at: datetime
    updated_at: datetime


class TaskList(BaseModel):
    items: list[TaskRead]
    total: int
    page: int
    limit: int
