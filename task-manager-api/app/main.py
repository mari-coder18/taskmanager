from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from . import crud, models, schemas
from .database import Base, engine, get_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Task Management API",
    description="A simple REST API to manage tasks, with filtering, sorting, "
    "pagination and a status workflow (pending -> in_progress -> done).",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(crud.InvalidStatusTransition)
async def invalid_transition_handler(request: Request, exc: crud.InvalidStatusTransition):
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)})


def _get_or_404(db: Session, task_id: int) -> models.Task:
    task = crud.get_task(db, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")
    return task


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}


@app.post("/tasks", response_model=schemas.TaskRead, status_code=201, tags=["tasks"])
def create_task(data: schemas.TaskCreate, db: Session = Depends(get_db)):
    return crud.create_task(db, data)


@app.get("/tasks", response_model=schemas.TaskList, tags=["tasks"])
def list_tasks(
    status: models.TaskStatus | None = None,
    priority: models.TaskPriority | None = None,
    sort: schemas.SortField = schemas.SortField.created_at,
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    items, total = crud.list_tasks(db, status, priority, sort, page, limit)
    return schemas.TaskList(items=items, total=total, page=page, limit=limit)


@app.get("/tasks/{task_id}", response_model=schemas.TaskRead, tags=["tasks"])
def get_task(task_id: int, db: Session = Depends(get_db)):
    return _get_or_404(db, task_id)


@app.put("/tasks/{task_id}", response_model=schemas.TaskRead, tags=["tasks"])
def update_task(task_id: int, data: schemas.TaskUpdate, db: Session = Depends(get_db)):
    return crud.update_task(db, _get_or_404(db, task_id), data)


@app.delete("/tasks/{task_id}", status_code=204, tags=["tasks"])
def delete_task(task_id: int, db: Session = Depends(get_db)):
    crud.delete_task(db, _get_or_404(db, task_id))
