# Simple CRUD API Server

## What this is

A simple API server that waits requests and sends back responses.

## How to install and run it

- Clone this repository
- Install [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Run `uv run fastapi dev` in the terminal to spin it up
- You can test the API using `curl` commands like `curl -i http://localhost:8000/tasks/1` in a different terminal or by opening it in your browser with the URL `http://localhost:8000/docs`

```bash
victorthegreat@VictortheGreat:~/flyrank-python-backend$ curl -i http://localhost:8000/tasks/1
HTTP/1.1 200 OK
date: Wed, 15 Jul 2026 17:15:18 GMT
server: uvicorn
content-length: 49
content-type: application/json

{"task_id":1,"title":"Water plants","done":false}
```

![Swagger UI](./screenshots/Swagger_UI.png)
