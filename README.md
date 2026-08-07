# Simple CRUD API Server

## What this is

A simple To-Do API server that waits for requests and sends back responses. Contanerized using Docker, it uses a Postgres Docker container as a database to avoid any complicated database setup while enabling data persistence regardless of server restarts. The database lives in a Docker volume that is created automatically during `docker compose up`.

## How to install and run it

- Clone this repository.
- Create a `.env` file in the cloned repository, copy the content of `.env.example` into it and set all the variables with your desired values.
- Run `docker compose up -d` in the terminal to startup the server.
- You can test the API using `curl` commands like `curl -i http://localhost:8000/tasks` in your terminal or by opening it in your browser with the URL `http://localhost:8000/docs`.

### Available Endpoints

| Method | Endpoint | Description | Request Body | Query Parameters | Success Response |
|--------|----------|-------------|--------------|------------------|------------------|
| GET | `/` | Returns API metadata and available endpoints. | None | None | `200 OK` |
| GET | `/tasks` | Returns all tasks. Can filter by completion status and search by title. | None | `done` (bool, optional), `search` (string, optional) | `200 OK` → `Task[]` |
| GET | `/tasks/{task_id}` | Returns a single task by ID. | None | None | `200 OK` → `Task` |
| POST | `/tasks` | Creates a new task. | `{ "title": "string" }` | None | `201 Created` → `Task` |
| PUT | `/tasks/{task_id}` | Updates an existing task. Supports partial updates. | `{ "title": "string", "done": true }` (both optional, at least one required) | None | `200 OK` → `Task` |
| DELETE | `/tasks/{task_id}` | Deletes a task by ID. | None | None | `204 No Content` |
| GET | `/stats` | Returns task statistics (total, completed, open). | None | None | `200 OK` |
| POST | `/reset` | Deletes all tasks and reseeds the database with default tasks. | None | None | `200 OK` → `Task[]` |
| GET | `/health` | Health check endpoint. | None | None | `200 OK` |

### Example Request Output

```bash
victorthegreat@VictortheGreat:~/flyrank-python-backend$ curl -i http://localhost:8000/tasks
HTTP/1.1 200 OK
date: Mon, 03 Aug 2026 10:05:54 GMT
server: uvicorn
content-length: 506
content-type: application/json

[
  {
    "updated_at": "2026-08-03T09:00:37.815816",
    "title": "Do laundry",
    "done": false,
    "created_at": "2026-08-03T09:00:37.815783",
    "task_id": 3
  },
  {
    "updated_at": "2026-08-03T09:00:37.815711",
    "title": "Wash car",
    "done": true,
    "created_at": "2026-08-03T09:00:37.815695",
    "task_id": 2
  },
  {
    "updated_at": "2026-08-03T09:00:37.815533",
    "title": "Water plants",
    "done": false,
    "created_at": "2026-08-03T09:00:37.815509",
    "task_id": 1
  }
]
```

### Swagger UI

![Swagger UI](./screenshots/Swagger_UI.png)

### DBeaver Screenshot of Data in the Postgres Database

![DB Beaver](./screenshots/DBeaver.png)

### Cost of Table Shape Change

- Adding new columns to an existing database table (changing the shape of a table) causes an internal server error
- The server will still startup but because the server is expected to return a list of tasks with very different keys - keys representing columns the existing table did not have - it will instead raise an operational error.

### Why volumes exist

- Specifying a volume ensures data persistence.
- If you don't specify a volume, you risk having inconsistent data becuase `docker compose up` will create a volume for every database container (when you recreate or scale up your database container)

### Example Docker command outputs from creating and running a Postgres container

```bash
victorthegreat@VictortheGreat:~/flyrank-python-backend$ docker run --name taskdb -e POSTGRES_PASSWORD=dev -e POSTGRES_DB=tasks -p 5432:5432 -v taskdata:/var/lib/postgresql -d postgres:alpine
Unable to find image 'postgres:alpine' locally
alpine: Pulling from library/postgres
55afa1ecc21d: Pull complete 
c789cfcee1a8: Pull complete 
21225587b6ee: Pull complete 
8c4cf0b70797: Pull complete 
d5392b8b2486: Pull complete 
76b8b44efa5a: Pull complete 
d5c3772878da: Pull complete 
9530417d1dbb: Pull complete 
c24407d2ec97: Pull complete 
71608f5c0921: Download complete 
32a5a1abaaf0: Download complete 
Digest: sha256:9a8afca54e7861fd90fab5fdf4c42477a6b1cb7d293595148e674e0a3181de15
Status: Downloaded newer image for postgres:alpine
cc9873fceb1a3b5b32434e9366ba162789be8ae49621eafe5dfefd5b0d8deff7
victorthegreat@VictortheGreat:~/flyrank-python-backend$ docker ps
CONTAINER ID   IMAGE             COMMAND                  CREATED          STATUS          PORTS                                         NAMES
cc9873fceb1a   postgres:alpine   "docker-entrypoint.s…"   27 seconds ago   Up 21 seconds   0.0.0.0:5432->5432/tcp, [::]:5432->5432/tcp   taskdb
victorthegreat@VictortheGreat:~/flyrank-python-backend$ docker stop cc9873fceb1a
cc9873fceb1a
victorthegreat@VictortheGreat:~/flyrank-python-backend$ docker start taskdb
taskdb
victorthegreat@VictortheGreat:~/flyrank-python-backend$ docker exec -it taskdb psql -U postgres -d tasks
psql (18.4)
Type "help" for help.

tasks=# \dt
Did not find any tables.
tasks=# \q
victorthegreat@VictortheGreat:~/flyrank-python-backend$ docker stop taskdb
taskdb
victorthegreat@VictortheGreat:~/flyrank-python-backend$
```

## AI vs me

### Prompt 1 (Recreating the API)

```txt
Build a to-do list API using FastAPI. It should have functionalities to create, read, update, and delete tasks. The API should use in-memory storage. There should also be a root endpoint that describes the API (name, version, and available resource endpoints) and a health endpoint. Use the appropriate status codes for successes and errors. Endpoints will be tested by me using curl and Swagger UI.

A task should include:

- a server-assigned unique identifier (integer),
- a required human-readable description (text),
- a completion state (boolean).

You may choose appropriate property names for these values, but the names must be used consistently throughout the API.

Validation Requirements:

- Request bodies must be valid JSON.
- Resource identifiers are integers.
- All successful task responses must include the task identifier, description, and completion state.
- Clients must not send properties other than those defined by the API. Requests containing unknown properties should be rejected.
- GET, PUT, and DELETE operations on a task return 404 if no task exists with the requested identifier.
- Successful creation returns 201 Created.
- Successful deletion returns 204 No Content with an empty body.
- Use standard HTTP status codes consistently. Validation errors should return a client error status, and successful operations should return the appropriate success status.
- Creating a task requires the task description. It must be a non-empty, non-whitespace string.
- Updating a task may modify the description, the completion state, or both. At least one updatable property must be supplied.
- The identifier is assigned by the server and cannot be modified by clients.

Use uv for the Python Environment setup and all files including the API should be placed in a directory called ai-version in the /home/victorthegreat/flyrank-python-backend directory
```

***Differences from mine***

- **What it did better:** It encapsulated content validation rules in the Pydantic model base classes and it chose to raise FastAPI's builtin HTTPException method to generate error responses.
- **What it got wrong:** It did not use 400 status code for empty or invalid body cases. It probably thought the 422 status code that Pydantic returns by default for invalid types was enough.
- **What I forgot to specify:** I forgot to specify that it should have pre-filled tasks.

### Prompt 2 (Replacing in-memory with a SQLite Database)

```txt
I want you to use an sqlite database called tasks.db instead of in-memory. Use sqlmodel. make sure the table and database exists at startup and is created in the case that it is not. also seed in tasks if the table is empty at startup. when implementing changes to the endpoints ensure that the queries are safe from injection. also ensure to keep the behaviour on all endpoints identical to when in-memory was used.
```

***Differences from mine***

- **What it did better:** It changed just the Task class from a BaseModel to a SQLModel, acknowledging that the models have different purposes and only one of them should represent an Object-Relational Mapping (ORM) entity. I now see the merit of having a Task class and a TaskResponse class. One could say it was thinking ahead in the last prompt response by thoroughly separating concerns.
- **What it got wrong:** This might be nitpicking but it is the only wrong thing I can make out. It called the `order_by` method when returning all tasks in the `GET /tasks` function. It did not ask it to do that.
- **What I forgot to specify:** I forgot to specify that it should use a 400 status code for empty and invalid body cases this time.

### Prompt 3 (Containerizing the stack)

```txt
Now, containerize the API onto Postgres using docker compose. Ensure the seed-once-and-only-when-empty rule, the endpoints still have the expected behaviour, ensure data security (use parameterized quries if needed), passwords and other credentials come from a .env (avoid hardcoding credentials), data persistence by using a volume, and a one-command startup with docker compose. Do not go outside the ai-version/ directory for any reason.
```

***Differences from mine***

- **What it did better:** It wrote a database URL builder using `sqlalchemy` URL constructor. You just need to specify desired parameters (username, password port, host and database name), it constructs the URL for you. You can construct the URL yourself and put it in the `.env`, it will find it. It created a README to describe the API and startup
- **What it got wrong:** It is not loading variables from the `.env`. It created it but forgot to write the loading logic. It still used hardcoded credentials.
- **What I forgot to specify:** I don't think I forgot to specify anything.
