from contextlib import asynccontextmanager
from json import dumps
from typing import Any

from fastapi import FastAPI, Depends, HTTPException
from fastapi.responses import JSONResponse, Response
from sqlmodel import Field, Session, SQLModel, create_engine, select


class Tasks(SQLModel, table=True):
    task_id: int | None = Field(default=None, primary_key=True)
    title: str = Field(index=True)
    done: bool = Field(default=False, index=True)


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
        "endpoints": ["/tasks", "/tasks/{id}"],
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

    return session.exec(result).all()


@app.get("/tasks/{task_id}", response_model=Tasks)
async def get_task(task_id: int, session: Session = Depends(get_session)):
    task = session.exec(select(Tasks).where(Tasks.task_id == task_id)).first()

    if not task:
        raise HTTPException(status_code=404, detail=f"Task {task_id} not found")

    return task


@app.get("/stats")
async def get_stats():
    return {
        "total": len(tasks),
        "done": sum(task["done"] for task in tasks),
        "open": sum(not task["done"] for task in tasks),
    }


@app.post("/tasks", status_code=201, response_model=Tasks)
async def create_task(task: TaskCreate):
    global task_id_counter

    if task.title is None or not task.title.strip():
        return JSONResponse(
            status_code=400, content={"Bad Request": "Title is required"}
        )

    new_task = {"task_id": task_id_counter + 1, "title": task.title, "done": False}
    tasks.append(new_task)
    task_id_counter = new_task["task_id"]

    return new_task


@app.post("/reset", response_model=list[Tasks])
async def reset_tasks():
    global tasks, task_id_counter

    tasks = create_task_dict()
    task_id_counter = max((t["task_id"] for t in tasks), default=0)

    return tasks


@app.put("/tasks/{task_id}", response_model=Tasks)
async def update_task(task_id: int, update: TaskUpdate):
    for task in tasks:
        if task["task_id"] == task_id:
            if update.title is not None:
                if not update.title.strip():
                    return JSONResponse(
                        status_code=400, content={"error": "Title cannot be empty"}
                    )
                task["title"] = update.title

            if update.done is not None:
                task["done"] = update.done

            if update.title is None and update.done is None:
                return JSONResponse(
                    status_code=400, content={"error": "No fields to update"}
                )
            return task

    return JSONResponse(status_code=404, content={"error": f"Task {task_id} not found"})


@app.delete("/tasks/{task_id}", status_code=204)
async def delete_task(task_id: int):
    for task in tasks:
        if task["task_id"] == task_id:
            tasks.remove(task)
            return

    return JSONResponse(status_code=404, content={"error": f"Task {task_id} not found"})


@app.get("/health")
async def health():
    return {"status": "ok"}
