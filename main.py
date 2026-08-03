import os
import redis
import asyncio
import logging
from redis.asyncio import Redis
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from json import dumps
from typing import Any

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import Response
from sqlmodel import (
    Field,
    Session,
    SQLModel,
    case,
    create_engine,
    delete,
    func,
    select,
    literal,
)


load_dotenv()


logger = logging.getLogger("uvicorn")
REDIS_URL = os.environ["REDIS_URL"]


async def ping_redis_once():
    try:
        redis = Redis.from_url(REDIS_URL)
        pong = await redis.ping()
        logger.info("Redis reachable: %s", pong)
    except Exception as e:
        logger.warning("Redis ping failed: %s", e)
    finally:
        await redis.aclose()


def utc_now():
    return datetime.now(UTC)


class Tasks(SQLModel, table=True):
    task_id: int | None = Field(default=None, primary_key=True)
    title: str = Field()
    done: bool = Field(default=False, index=True)
    created_at: datetime = Field(default_factory=utc_now, index=True, nullable=False)
    updated_at: datetime = Field(default_factory=utc_now, index=True, nullable=False)


class TaskCreate(SQLModel):
    title: str | None = None


class TaskUpdate(SQLModel):
    title: str | None = None
    done: bool | None = None


DATABASE_URL = os.environ["DATABASE_URL"]


def seed_tasks():
    return [
        Tasks(title="Water plants", done=False),
        Tasks(title="Wash car", done=True),
        Tasks(title="Do laundry", done=False),
    ]


engine = create_engine(
    DATABASE_URL,
    echo=os.getenv("SHOW_SQL_LOGS", "false").lower() == "true",
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        exists = session.exec(select(Tasks.task_id).limit(1)).first()

        if exists is None:
            session.add_all(seed_tasks())
            session.commit()

    asyncio.create_task(ping_redis_once())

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


def get_session():
    with Session(engine) as session:
        yield session


@app.get("/")
async def root():
    return {
        "name": "Task API",
        "version": "1.0",
        "endpoints": ["/tasks", "/tasks/{id}", "/health", "/stats", "/reset"],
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
    statement = select(Tasks).where(Tasks.task_id == task_id)
    task = session.exec(statement).first()

    if task is None:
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
async def reset_tasks(session: Session = Depends(get_session)):
    session.exec(delete(Tasks))
    session.commit()

    session.add_all(seed_tasks())
    session.commit()

    return session.exec(select(Tasks)).all()


@app.put("/tasks/{task_id}", response_model=Tasks)
async def update_task(
    task_id: int, update: TaskUpdate, session: Session = Depends(get_session)
):
    statement = select(Tasks).where(Tasks.task_id == task_id)
    task = session.exec(statement).first()

    if task is None:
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
async def health(session: Session = Depends(get_session)):
    try:
        session.exec(select(literal(1))).one()
        return {"db": "ok"}
    except Exception:
        raise HTTPException(
            status_code=503,
            detail={
                "db": "unreachable",
            },
        )
