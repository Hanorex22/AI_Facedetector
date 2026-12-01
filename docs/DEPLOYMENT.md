# Deployment & Operations Guide

## Quick Start (Docker Compose)
To launch the full production environment (Frontend, Backend, PostgreSQL, Redis):

```bash
docker-compose up -d --build
```

Access services:
- Frontend Web App: `http://localhost:3000`
- Backend REST API: `http://localhost:8000`
- Interactive OpenAPI Docs: `http://localhost:8000/api/v1/docs`

## Environment Variables (.env)
```env
DATABASE_URL=postgresql+asyncpg://spectacle:spectacle_secret@localhost:5432/spectacle_advisor
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your_secure_random_jwt_secret
STORAGE_ENDPOINT=
STORAGE_BUCKET=spectacle-advisor
STORAGE_ACCESS_KEY=
STORAGE_SECRET_KEY=
```
