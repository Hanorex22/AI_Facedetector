# Deployment & Operations Guide

## 1. Running Locally (Zero External Dependencies)

The project includes an automatic SQLite fallback and local file storage, allowing immediate development without Docker or cloud services:

```bash
# 1. Start FastAPI Backend (Terminal 1)
source backend/venv/bin/activate
export PYTHONPATH=.
python3 backend/main.py

# 2. Start Next.js Frontend (Terminal 2)
export PATH="$HOME/.local/node/bin:$PATH"
cd frontend
npm run dev
```

Frontend will run at `http://localhost:3000` and proxy `/api/*` to `http://127.0.0.1:8000`.

---

## 2. Production Docker Deployment

A multi-container setup running PostgreSQL 16, Redis 7, FastAPI, and Next.js is configured in `docker-compose.yml`:

```bash
docker-compose up --build -d
```

### Services Orchestrated:
- **`db`**: PostgreSQL 16 (`port 5432`)
- **`redis`**: Redis 7 Cache (`port 6379`)
- **`backend`**: Python FastAPI Uvicorn worker (`port 8000`)
- **`frontend`**: Next.js Production Container (`port 3000`)

---

## 3. Environment Variables (`.env`)

| Variable | Description | Example |
|----------|-------------|---------|
| `DATABASE_URL` | SQLAlchemy connection URI | `postgresql+asyncpg://spectacle:pass@db:5432/spectacle_db` |
| `REDIS_URL` | Redis cache URI | `redis://redis:6379/0` |
| `SECRET_KEY` | JWT signing secret | `your-cryptographic-secret-key-32-chars` |
| `STORAGE_DIR` | Local disk storage path | `/app/storage` |
| `NEXT_PUBLIC_API_URL` | Client API endpoint | `http://localhost:8000/api/v1` |

---

## 4. Health & Monitoring Probes

- **Liveness probe**: `GET /health` (returns `{"status": "ok"}`)
- **Readiness probe**: `GET /ready` (checks database connection)
