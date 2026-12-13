# Deployment Guide

## Architecture Recommendations

- **API Service (`docker/Dockerfile.api`)**: Run behind HTTPS reverse proxy (Nginx, Render, Railway, ECS, Fly.io) with persistent WebSocket support.
- **Background Worker & Beat (`docker/Dockerfile.worker`)**: Run as dedicated always-on worker processes connected to managed PostgreSQL and Redis.
- **Do NOT use serverless functions (e.g. Vercel Serverless)** as the primary host for persistent WebSockets (`/ws/*`) or Celery Beat/Workers, because serverless invocations terminate connections and cannot maintain long-running worker loops. Vercel may only be used for stateless HTTP endpoints if WebSockets and workers are hosted separately.
- **Object Storage**: Configure `STORAGE_PROVIDER=s3` with S3/R2/GCS-compatible bucket credentials in production so API and Worker containers share audio files.

## Render / Railway Deployment

1. **Web Service (API)**:
   - Build: `pip install -r requirements.txt`
   - Start: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Health check: `GET /api/v1/health`
2. **Background Worker Service**:
   - Start: `celery -A app.workers.celery_app:celery_app worker --loglevel=info -Q default,meetings,integrations`
3. **Scheduler Service (Celery Beat)**:
   - Start: `celery -A app.workers.celery_app:celery_app beat --loglevel=info`
4. **Managed Add-ons**: PostgreSQL 16 + Redis 7.
