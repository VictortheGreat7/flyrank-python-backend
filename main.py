from fastapi import FastAPI
from fastapi.responses import JSONResponse
from pydantic import BaseModel


class Task(BaseModel):
    title: str

app = FastAPI()


tasks = [
    {
        "id": 1,
        "title": "",
        "done": False
    },
    {
        "id": 2,
        "title": "",
        "done": True
    }
]


id_counter = len(tasks) + 1


@app.get("/")
async def root():
    return {"name": "Task API", "version": "1.0", "endpoints": ["/tasks"]}


@app.get("/tasks")
async def get_tasks():
    return tasks


@app.get("/tasks/{id}")
async def get_task(id: int):
    for task in tasks:
        if task["id"] == id:
            return task

    return JSONResponse(
        status_code=404,
        content={"error": f"Task {id} not found"}
    )


@app.post("/tasks", status_code=201)
async def create_task(task: Task):
    global id_counter

    if not task.title.strip():
        return JSONResponse(
            status_code=400,
            content={"Bad Request": "Title is required"}
        )

    new_task = {
        "id": id_counter,
        "title": task.title,
        "done": False
    }

    tasks.append(new_task)
    id_counter += 1
    return new_task
    


@app.get("/health")
async def health():
    return {"status": "ok"}
