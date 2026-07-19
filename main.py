from json import dumps
from typing import List, Any
from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.responses import JSONResponse, Response


def create_task_dict():
    return [
        {"task_id": 1, "title": "Water plants", "done": False},
        {"task_id": 2, "title": "Wash car", "done": True},
        {"task_id": 3, "title": "Do laundry", "done": False},
    ]


class TaskCreate(BaseModel):
    title: str | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    done: bool | None = None


class TaskResponse(BaseModel):
    task_id: int
    title: str
    done: bool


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


app = FastAPI(default_response_class=PrettyJSONResponse)
tasks = create_task_dict()
task_id_counter = max((t["task_id"] for t in tasks), default=0)


@app.get("/")
async def root():
    return {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}


@app.get("/tasks", response_model=List[TaskResponse])
async def get_tasks(done: bool | None = None, search: str | None = None):
    result = tasks

    if done is not None:
        result = [task for task in tasks if task["done"] == done]

    if search is not None:
        result = [task for task in tasks if search.lower() in task["title"].lower()]

    return result


@app.get("/tasks/{task_id}", response_model=TaskResponse)
async def get_task(task_id: int):
    for task in tasks:
        if task["task_id"] == task_id:
            return task

    return JSONResponse(status_code=404, content={"error": f"Task {task_id} not found"})


@app.get("/stats")
async def get_stats():
    return {
        "total": len(tasks),
        "done": sum(task["done"] for task in tasks),
        "open": sum(not task["done"] for task in tasks),
    }


@app.post("/tasks", status_code=201, response_model=TaskResponse)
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


@app.post("/reset", response_model=List[TaskResponse])
async def reset_tasks():
    global tasks, task_id_counter

    tasks = create_task_dict()
    task_id_counter = max((t["task_id"] for t in tasks), default=0)

    return tasks


@app.put("/tasks/{task_id}", response_model=TaskResponse)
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
