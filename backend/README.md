# ai-mini Backend

This directory contains the backend foundation for the ai-mini project.

## What is included

- FastAPI application entrypoint in `app/main.py`
- Async PostgreSQL-ready SQLAlchemy setup
- Pydantic v2 settings in `app/core/config.py`
- CORS and request logging middleware
- Alembic migration scaffolding
- A single health endpoint at `GET /health`
- JWT authentication endpoints at `/api/auth/*`

## Authentication

The auth module supports registration, login, refresh, logout, and `GET /api/auth/me`.

Environment variables used by auth:

- `SECRET_KEY`
- `JWT_ALGORITHM`
- `ACCESS_TOKEN_EXPIRE_MINUTES`
- `REFRESH_TOKEN_EXPIRE_DAYS`

## Run locally

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8001
```

## Environment

Copy `.env.example` to `.env` and adjust the values for your environment.
