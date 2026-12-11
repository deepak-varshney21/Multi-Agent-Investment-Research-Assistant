# Docker Setup Guide — The Research Desk

The complete stack (**PostgreSQL 16**, **FastAPI Backend**, and **Nginx-served React Frontend**) is containerized in `docker-compose.yml`.

## Architecture

- **`postgres`**: Official `postgres:16-alpine` with persistent volume `postgres_data`, healthcheck (`pg_isready`), and **internal-only** port exposure (`expose: ["5432"]` — not bound publicly).
- **`backend`**: Non-root Python 3.12 container running `alembic upgrade head` on startup followed by `uvicorn backend.main:app --host 0.0.0.0 --port 8000 --workers 2`, with `/api/ready` healthcheck.
- **`frontend`**: Multi-stage Node 22 build served by `nginx:1.27-alpine`, proxying `/api/*` (including SSE streams) to `backend:8000` over the internal `research_desk_internal` bridge network.

## Running Locally with Docker Compose

```bash
# 1. Create environment file (never commit real secrets)
cp .env.production.example .env

# 2. Populate required secrets in .env:
#    POSTGRES_PASSWORD, JWT_SECRET_KEY, GEMINI_API_KEY, OPENROUTER_API_KEY, GROQ_API_KEY, NEWS_API_KEY, TAVILY_API_KEY

# 3. Build and start all services
docker compose up --build -d

# 4. Inspect service health & logs
docker compose ps
docker compose logs -f backend
```

Access the application:
- **Frontend UI:** `http://localhost:8080`
- **Backend API / Swagger Docs:** `http://localhost:8000/docs`
- **Readiness Probe:** `http://localhost:8000/api/ready`

## Stopping & Clean Up

```bash
# Stop containers while preserving PostgreSQL volume
docker compose down

# Stop and remove database volume (destructive)
docker compose down -v
```
