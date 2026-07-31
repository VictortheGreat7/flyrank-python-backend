# Simple CRUD API Server

## What this is

A simple To-Do API server that waits for requests and sends back responses. It uses SQLite as a database to avoid any complicated database setup while enabling data persistence regardless of server restarts. The database lives on single file called `task.db` that is created automatically at server startup.

## How to install and run it

- Clone this repository
- Install [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Run `uv sync` in the cloned repository
- Run `uv run fastapi dev` in the terminal to startup the server
- You can test the API using `curl` commands like `curl -i http://localhost:8000/tasks` in a different terminal or by opening it in your browser with the URL `http://localhost:8000/docs`

```bash
victorthegreat@VictortheGreat:~/flyrank-python-backend$ curl -i http://localhost:8000/tasks
HTTP/1.1 200 OK
date: Fri, 31 Jul 2026 18:45:23 GMT
server: uvicorn
content-length: 149
content-type: application/json

[
  {
    "done": false,
    "task_id": 1,
    "title": "Water plants"
  },
  {
    "done": false,
    "task_id": 3,
    "title": "Do laundry"
  }
]
```

![Swagger UI](./screenshots/Swagger_UI.png)

### DB Browser Query Example

![DB Browser](./screenshots/DB_Browser.png)

I ran a delete query on all done tasks. The browser returned information on errors during execution (of which there was none), the result of the execution (which was a success, took 68 milliseconds to run and affected just one row), and what lines in the SQL query were executed (which just line 1 because the query was a single line)

***Query***

```sql
DELETE FROM tasks WHERE done = 1;
```

### Cost of Table Shape Change

- Adding new columns to an existing database table (changing the shape of a table) causes an internal server error
- The server will still startup but because the server is expected to return a list of tasks with very different keys - keys representing columns the existing table did not have - it will instead raise an operational error.

## AI vs me

### Prompt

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

### Differences

- **No Pre-filled tasks:** I forgot to specify that
- **Moved validation rules to Pydantic model classes:** Instead of having validation handled in the route functions, it encapsulated them in the Pydantic model base classes.
- **Uses FastAPI's HTTPException for error responses:** Instead of returning a JSONResponse for errors, it raises FastAPI's builtin HTTPException method to generate them.
