# HuddlePilot — Integrated Frontend & Backend

**HuddlePilot** is an AI-powered workplace assistant that converts conversations into actionable work.

## Repository Structure

- **`/` (Root)**: Next.js 15 + React 18 + Zustand + Tailwind CSS v4 frontend (`app/`, `components/`, `hooks/`, `lib/`).
- **`/backend`**: FastAPI + SQLAlchemy 2.0 Async + Alembic + PostgreSQL + Redis + Celery + WebSockets backend.
- **`/docs/FRONTEND_BACKEND_MAPPING.md`**: Complete mapping between every frontend view/component and its backend endpoint.

## Quick Start (Local Development)

### 1. Start the Backend (`http://localhost:8000`)

```bash
cd backend
cp .env.example .env
# For local dev without external keys:
# DATABASE_URL=sqlite+aiosqlite:///./huddlepilot.db
# AI_PROVIDER=mock
# STT_PROVIDER=mock
# TTS_PROVIDER=mock

python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Swagger UI: `http://localhost:8000/docs`

### 2. Start the Frontend (`http://localhost:3001`)

```bash
cp .env.example .env.local
npm install
npm run dev
```

Open `http://localhost:3001` and click **Sign In** in the header to register or log in against the live backend.

### 3. Run Tests & Production Build

```bash
# Frontend typecheck & production build
npm run build

# Backend test suite
cd backend
pytest -v
```
