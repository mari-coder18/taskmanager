from sqlalchemy import case, desc, func, select
from sqlalchemy.orm import Session

from . import models, schemas
from .models import Task, TaskPriority, TaskStatus

# Status workflow: pending -> in_progress -> done
ALLOWED_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.pending: {TaskStatus.in_progress},
    TaskStatus.in_progress: {TaskStatus.done},
    TaskStatus.done: set(),
}


class InvalidStatusTransition(Exception):
    def __init__(self, current: TaskStatus, new: TaskStatus):
        self.current, self.new = current, new
        super().__init__(f"Cannot move task from '{current.value}' to '{new.value}'")


# Priority is stored as text, so sort it by meaning (low < medium < high).
_priority_rank = case(
    (Task.priority == TaskPriority.high, 3),
    (Task.priority == TaskPriority.medium, 2),
    else_=1,
)
_SORT_COLUMNS = {
    "created_at": Task.created_at,
    "due_date": Task.due_date,
    "priority": _priority_rank,
    "title": Task.title,
}


def create_task(db: Session, data: schemas.TaskCreate) -> Task:
    task = Task(**data.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


def get_task(db: Session, task_id: int) -> Task | None:
    return db.get(Task, task_id)


def list_tasks(
    db: Session,
    status: TaskStatus | None,
    priority: TaskPriority | None,
    sort: schemas.SortField,
    page: int,
    limit: int,
) -> tuple[list[Task], int]:
    stmt = select(Task)
    if status:
        stmt = stmt.where(Task.status == status)
    if priority:
        stmt = stmt.where(Task.priority == priority)

    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

    name = sort.value.lstrip("-")
    column = _SORT_COLUMNS[name]
    descending = sort.value.startswith("-")
    ordering = desc(column) if descending else column
    # Tasks without a value (e.g. no due date) always go last; id keeps order stable.
    stmt = stmt.order_by(column.is_(None), ordering, Task.id)

    stmt = stmt.offset((page - 1) * limit).limit(limit)
    return list(db.scalars(stmt).all()), total


def update_task(db: Session, task: Task, data: schemas.TaskUpdate) -> Task:
    changes = data.model_dump(exclude_unset=True)

    new_status = changes.get("status")
    if new_status is not None and new_status != task.status:
        if new_status not in ALLOWED_TRANSITIONS[task.status]:
            raise InvalidStatusTransition(task.status, new_status)

    if "title" in changes and changes["title"] is None:
        changes.pop("title")  # title is required; ignore explicit null
    if "status" in changes and changes["status"] is None:
        changes.pop("status")
    if "priority" in changes and changes["priority"] is None:
        changes.pop("priority")

    for field, value in changes.items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task: Task) -> None:
    db.delete(task)
    db.commit()
