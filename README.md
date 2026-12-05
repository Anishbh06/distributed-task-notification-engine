# Distributed Task & Notification Engine

[![tests](https://github.com/Anishbh06/distributed-task-notification-engine/actions/workflows/ci.yml/badge.svg)](https://github.com/Anishbh06/distributed-task-notification-engine/actions/workflows/ci.yml)

An API for submitting heavy background tasks with real-time WebSocket progress updates. Built for high-concurrency workloads with modular architecture.

Demo video: https://www.loom.com/share/58f4c1919a654f1c941e7e94dcc2ded9

Live demo: [open the app](https://live-demos-1usa.onrender.com/tasks-app/) (start tasks, watch live progress) or the [Swagger UI](https://live-demos-1usa.onrender.com/tasks/docs). Register, create a task, then watch progress on the WebSocket. The free host sleeps when idle, so the first request can take up to a minute. The hosted copy runs tasks inside the API process (no Celery worker or Redis, `INLINE_TASKS=true`) because free hosting has no workers. The full Celery + Redis setup is the Docker Compose one below.

![Task Engine live demo](https://raw.githubusercontent.com/Anishbh06/live-demos/main/screenshots/tasks.png)

## Architecture

```mermaid
flowchart TB
    subgraph Client [Client Layer]
        ClientApp[Web/Mobile Client]
    end

    subgraph API [FastAPI API]
        POST[POST /tasks]
        WS[WS /ws/tasks/task_id]
        Auth[JWT Auth]
    end

    subgraph Broker [Redis]
        CeleryQueue[Celery Task Queue]
        PubSub[Pub/Sub Channel]
    end

    subgraph Workers [Celery Workers]
        Worker[Background Worker]
    end

    subgraph Data [PostgreSQL]
        TasksTable[tasks Table]
    end

    ClientApp -->|1. Submit task| POST
    POST -->|2. Enqueue| CeleryQueue
    POST -->|3. Return task_id| ClientApp
    ClientApp -->|4. Connect| WS
    CeleryQueue -->|5. Consume| Worker
    Worker -->|6. Update status| TasksTable
    Worker -->|7. Publish progress| PubSub
    PubSub -->|8. Subscribe| WS
    WS -->|9. Stream progress 0-100%| ClientApp
```

## Tech Stack

- **Framework:** FastAPI (Async) with Pydantic v2
- **Database:** PostgreSQL with SQLAlchemy 2.0 (Async) and Alembic
- **Task Queue:** Redis + Celery
- **Real-time:** WebSockets with Redis Pub/Sub
- **Security:** JWT (HS256) + Argon2 password hashing
- **Deployment:** Docker Compose, Render Blueprint

## Project Structure

```
app/
  api/         # Routes and dependencies
  core/        # Config, security, Celery, Redis Pub/Sub
  models/      # SQLAlchemy models
  schemas/     # Pydantic schemas
  repositories/# Data access layer
  services/    # Business logic
  db/          # Database session
workers/       # Celery task definitions
alembic/       # Migrations
tests/         # Pytest integration tests
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.12+ (for local development)

### Run with Docker

```bash
cp .env.example .env
docker-compose up --build
```

API: http://localhost:8000  
Docs: http://localhost:8000/docs

### Local Development

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # Unix
pip install -r requirements.txt
cp .env.example .env
# Start Postgres and Redis (e.g. docker-compose up postgres redis)
alembic upgrade head
uvicorn app.main:app --reload
celery -A app.core.celery_app worker --loglevel=info   # In another terminal
```

## API Summary

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/register` | Register user |
| POST | `/api/v1/auth/login` | Login, get JWT |
| POST | `/api/v1/tasks` | Create task (auth required) |
| GET | `/api/v1/tasks/{task_id}` | Get task status (auth required) |
| WS | `/api/v1/ws/tasks/{task_id}?token=<jwt>` | Live progress stream |

### Example Flow

1. **Register/Login:** `POST /api/v1/auth/login` with `{email, password}` → receive `access_token`
2. **Create Task:** `POST /api/v1/tasks` with `Authorization: Bearer <token>` → receive `task_id`
3. **Stream Progress:** Connect WebSocket to `/api/v1/ws/tasks/{task_id}?token=<token>` for 0%→100% updates

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL async URL | `postgresql+asyncpg://...` |
| `REDIS_URL` | Redis connection | `redis://localhost:6379/0` |
| `CELERY_BROKER_URL` | Celery broker | `redis://localhost:6379/1` |
| `JWT_SECRET_KEY` | JWT signing key | (required in prod) |
| `JWT_ALGORITHM` | JWT algorithm | `HS256` |
| `JWT_EXPIRE_MINUTES` | Token TTL | `60` |
| `PROGRESS_CHANNEL` | Redis Pub/Sub channel | `task:progress` |

## Testing

```bash
# Create test DB: createdb task_engine_test
# Or set TEST_DATABASE_URL
pytest -v
pytest --cov=app
```

Tests mock the Celery broker and Redis Pub/Sub; integration tests verify database state.

## Deployment (Render)

`render.yaml` is a Render Blueprint that provisions Postgres, Redis, the API and the worker.

1. Go to the [Render Dashboard](https://dashboard.render.com/)
2. Click **New +** and select **Blueprint**
3. Connect this repository
4. Click **Apply**

Render will automatically provision the underlying PostgreSQL database, managed Redis instance, the FastAPI web service, and the Celery background worker. All Environment Variables (like `DATABASE_URL`, `REDIS_URL`) are automatically wired.

## Windows Note

The `.gitattributes` file enforces LF line endings for `*.sh` scripts so Docker entrypoints work correctly on Windows (avoids CRLF-related errors).

## License

MIT
