from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, field_validator, model_validator

app = FastAPI(title="To-Do List API", version="0.1.0")

tasks: dict[int, dict] = {}
next_id: int = 1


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
            raise ValueError("At least one field (description, completed) must be supplied")
        if self.description is not None:
            if not self.description.strip():
                raise ValueError("Description must be a non-empty, non-whitespace string")
            self.description = self.description.strip()
        return self


class TaskResponse(BaseModel):
    id: int
    description: str
    completed: bool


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
def list_tasks():
    return list(tasks.values())


@app.post("/tasks", response_model=TaskResponse, status_code=201)
def create_task(body: TaskCreate):
    global next_id
    task = {"id": next_id, "description": body.description, "completed": False}
    tasks[next_id] = task
    next_id += 1
    return task


@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int):
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@app.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, body: TaskUpdate):
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if body.description is not None:
        task["description"] = body.description
    if body.completed is not None:
        task["completed"] = body.completed
    return task


@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int):
    task = tasks.get(task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    del tasks[task_id]
