# -------------------------------------------------------
# Stage 1: Build the application and install dependencies
# -------------------------------------------------------
FROM python:3.14-slim AS builder

# Copy uv binary
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

# Set the working directory
WORKDIR /app

# Copy the dependency files
COPY pyproject.toml uv.lock ./

# Install dependencies using uv
RUN uv sync --frozen --no-dev --compile-bytecode


# ---------------------------------
# Stage 2: Create the runtime image
# ---------------------------------
FROM python:3.14-slim

WORKDIR /app

# Copy the virtual environment from the builder stage
COPY --from=builder /app/.venv /app/.venv

# Copy the application
COPY main.py ./

# Add the uv-created virtual environment to PATH and make Python send logs immediately to stdout
ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

RUN useradd --create-home app
USER app

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
