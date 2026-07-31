from contextlib import asynccontextmanager
from datetime import datetime, timezone
from json import dumps
from typing import Any

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import Response
from sqlmodel import Field, Session, SQLModel, create_engine, select, func, case


def utc_now():
    return datetime.now(timezone.utc)


class Tasks(SQLModel, table=True):
    task_id: int | None = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    done: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=utc_now, index=True, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, index=True, nullable=False)


class TaskCreate(SQLModel):
    title: str | None = None


class TaskUpdate(SQLModel):
    title: str | None = None
    done: bool | None = None


engine = create_engine("sqlite:///./tasks.db", echo=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        exists = session.exec(select(Tasks.task_id).limit(1)).first()

        if exists is None:
            session.add_all(
                [
                    Tasks(title="Water plants", done=False),
                    Tasks(title="Wash car", done=True),
                    Tasks(title="Do laundry", done=False),
                ]
            )
            session.commit()

    yield


class PrettyJSONResponse(Response):
    media_type = "application/json"

    def render(self, content: Any) -> bytes:
        return (
            dumps(
                content,
                indent=2,
            )
            + "\n"
        ).encode("utf-8")


app = FastAPI(default_response_class=PrettyJSONResponse, lifespan=lifespan)


def create_task_dict():
    return [
        {"task_id": 1, "title": "Water plants", "done": False},
        {"task_id": 2, "title": "Wash car", "done": True},
        {"task_id": 3, "title": "Do laundry", "done": False},
    ]


def get_session():
    with Session(engine) as session:
        yield session


tasks = create_task_dict()
task_id_counter = max((t["task_id"] for t in tasks), default=0)


@app.get("/")
async def root():
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks", "/tasks/{id}", "/health"],
    }


@app.get("/tasks", response_model=list[Tasks])
async def get_tasks(
    done: bool | None = None,
    search: str | None = None,
    session: Session = Depends(get_session),
):
    result = select(Tasks)

    if done is not None:
        result = result.where(Tasks.done == done)
    if search is not None:
        result = result.where(Tasks.title.ilike(f"%{search}%"))

    result = result.order_by(func.lower(Tasks.title))

    return session.exec(result).all()


@app.get("/tasks/{task_id}", response_model=Tasks)
async def get_task(task_id: int, session: Session = Depends(get_session)):
    task = session.get(Tasks, task_id)

    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    return task


@app.get("/stats")
async def get_stats(
    session: Session = Depends(get_session),
):
    statement = select(
        func.count(Tasks.task_id).label("total"),
        func.sum(case((Tasks.done == True, 1), else_=0)).label("completed"),
    )

    stats = session.exec(statement).one()

    return {
        "total": stats.total,
        "done": stats.completed,
        "open": stats.total - stats.completed,
    }


@app.post("/tasks", status_code=201, response_model=Tasks)
async def create_task(payload: TaskCreate, session: Session = Depends(get_session)):
    if payload.title is None or not payload.title.strip():
        raise HTTPException(status_code=400, detail="Bad Request: Title is required")

    task = Tasks.model_validate(payload)

    session.add(task)
    session.commit()
    session.refresh(task)

    return task


@app.post("/reset", response_model=list[Tasks])
async def reset_tasks():
    global tasks, task_id_counter

    tasks = create_task_dict()
    task_id_counter = max((t["task_id"] for t in tasks), default=0)

    return tasks


@app.put("/tasks/{task_id}", response_model=Tasks)
async def update_task(
    task_id: int, update: TaskUpdate, session: Session = Depends(get_session)
):
    task = session.get(Tasks, task_id)

    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    updates = update.model_dump(exclude_unset=True)

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    if "title" in updates and not updates["title"].strip():
        raise HTTPException(status_code=400, detail="Title cannot be empty")

    for key, value in updates.items():
        setattr(task, key, value)

    task.updated_at = utc_now()

    session.add(task)
    session.commit()
    session.refresh(task)

    return task


@app.delete("/tasks/{task_id}", status_code=204)
async def delete_task(task_id: int, session: Session = Depends(get_session)):
    task = session.get(Tasks, task_id)

    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    session.delete(task)
    session.commit()


@app.get("/health")
async def health():
    return {"status": "ok"}
