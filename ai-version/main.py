import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, field_validator, model_validator
from sqlalchemy import URL
from sqlmodel import Field, Session, SQLModel, create_engine, select

POSTGRES_USER = os.environ.get("POSTGRES_USER", "todo")
POSTGRES_PASSWORD = os.environ.get("POSTGRES_PASSWORD", "todo")
POSTGRES_HOST = os.environ.get("POSTGRES_HOST", "localhost")
POSTGRES_PORT = os.environ.get("POSTGRES_PORT", "5432")
POSTGRES_DB = os.environ.get("POSTGRES_DB", "todo")


def build_database_url() -> str:
    if "DATABASE_URL" in os.environ:
        return os.environ["DATABASE_URL"]
    url = URL.create(
        "postgresql+psycopg",
        username=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        host=POSTGRES_HOST,
        port=int(POSTGRES_PORT),
        database=POSTGRES_DB,
    )
    return url.render_as_string(hide_password=False)


DATABASE_URL = build_database_url()

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SEED_TASKS = [
    {"description": "Buy groceries", "completed": False},
    {"description": "Write code", "completed": False},
    {"description": "Exercise", "completed": True},
]


def init_db():
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        existing = session.exec(select(Task)).first()
        if existing is None:
            for seed in SEED_TASKS:
                session.add(Task(**seed))
            session.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title="To-Do List API", version="0.1.0", lifespan=lifespan)


class Task(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    description: str
    completed: bool = False


class TaskCreate(BaseModel):
    description: str
    model_config = {"extra": "forbid"}

    @field_validator("description")
    @classmethod
    def validate_description(cls, v):
        if not v or not v.strip():
            raise ValueError("Description must be a non-empty, non-whitespace string")
        return v.strip()


class TaskUpdate(BaseModel):
    description: str | None = None
    completed: bool | None = None
    model_config = {"extra": "forbid"}

    @model_validator(mode="after")
    def validate_at_least_one(self):
        if self.description is None and self.completed is None:
            raise ValueError(
                "At least one field (description, completed) must be supplied"
            )
        if self.description is not None:
            if not self.description.strip():
                raise ValueError(
                    "Description must be a non-empty, non-whitespace string"
                )
            self.description = self.description.strip()
        return self


class TaskResponse(BaseModel):
    id: int
    description: str
    completed: bool


def get_session():
    with Session(engine) as session:
        yield session


@app.get("/")
def root():
    return {
        "name": "To-Do List API",
        "version": "0.1.0",
        "endpoints": {
            "GET /": "API information",
            "GET /health": "Health check",
            "GET /tasks": "List all tasks",
            "POST /tasks": "Create a task",
            "GET /tasks/{id}": "Get a task by ID",
            "PUT /tasks/{id}": "Update a task",
            "DELETE /tasks/{id}": "Delete a task",
        },
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/tasks", response_model=list[TaskResponse])
def list_tasks(session: Session = Depends(get_session)):
    return session.exec(select(Task).order_by(Task.id)).all()


@app.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(body: TaskCreate, session: Session = Depends(get_session)):
    task = Task(description=body.description, completed=False)
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(
    task_id: int, body: TaskUpdate, session: Session = Depends(get_session)
):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if body.description is not None:
        task.description = body.description
    if body.completed is not None:
        task.completed = body.completed
    session.add(task)
    session.commit()
    session.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, session: Session = Depends(get_session)):
    task = session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    session.delete(task)
    session.commit()
