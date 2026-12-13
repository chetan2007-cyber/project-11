# HuddlePilot Backend

**HuddlePilot** is a production-oriented, AI-powered workplace backend that converts team conversations (English, Kannada, and Kannada-English code-mixed speech) into structured summaries, verified tasks, dependency-aware schedules, proactive briefings, and bilingual voice execution (`Hey Pilot`).

**Backend Only**: No frontend/UI code is included. All capabilities are exposed via versioned REST APIs (`/api/v1`), WebSockets (`/ws/*`), and OpenAPI/Swagger (`/docs`).

---

## Core Pipeline

```
MEETING AUDIO -> AUDIO INGESTION -> STT (Deepgram/AssemblyAI/Whisper)
  -> SPEAKER DIARIZATION -> TRANSCRIPT SEGMENTATION -> AI MEETING INTELLIGENCE (Gemini/OpenAI)
  -> HUMAN REVIEW & APPROVAL (PENDING_REVIEW -> ASSIGNED/BLOCKED)
  -> UNIFIED TASK & PLANNER DB -> DAG DEPENDENCY ENGINE & CALENDAR SYNC
  -> PROACTIVE AUTOMATION (Celery Beat) & HEY PILOT VOICE ASSISTANT
```

## Quick Start (Local Development)

1. Copy environment file:
   ```bash
   cp .env.example .env
   ```
   For local testing without external API keys, set:
   ```env
   DATABASE_URL=sqlite+aiosqlite:///./huddlepilot.db
   AI_PROVIDER=mock
   STT_PROVIDER=mock
   TTS_PROVIDER=mock
   ```
2. Install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Run database migrations:
   ```bash
   alembic upgrade head
   ```
4. Start the API server:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
5. Open Swagger UI at `http://localhost:8000/docs`.

## Running Tests

```bash
pytest -v
```

## Docker Compose (Full Stack)

```bash
docker compose up --build
```
Starts PostgreSQL 16, Redis 7, FastAPI API (`:8000`), Celery Worker, and Celery Beat.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [Database Schema](docs/DATABASE_SCHEMA.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Setup Guide](docs/SETUP_GUIDE.md)
- [Integration Guide (Google, Microsoft, AI, STT, TTS)](docs/INTEGRATION_GUIDE.md)
- [Postman & WebSocket Testing Guide](docs/POSTMAN_GUIDE.md)
- [Deployment Guide (Docker, Render, Railway)](docs/DEPLOYMENT.md)
