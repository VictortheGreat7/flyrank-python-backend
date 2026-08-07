# To-Do List API

A FastAPI to-do list API backed by PostgreSQL, containerized with Docker Compose.

## Run

One command from this directory:

```sh
docker compose up --build
```

The API is served at http://localhost:8000 (Swagger UI at http://localhost:8000/docs).

## Configuration

Credentials are read from a `.env` file in this directory (see `.env.example` for
the template). Do not commit the real `.env`.
