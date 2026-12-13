# Setup & Environment Configuration Guide

## Credential Matrix

| Variable | Mandatory? | Notes |
|---|---|---|
| `SECRET_KEY`, `JWT_SECRET_KEY`, `JWT_REFRESH_SECRET_KEY` | **Mandatory in production** | Generate 32+ char random secrets (`openssl rand -hex 32`). |
| `TOKEN_ENCRYPTION_KEY` | **Mandatory in production** | 32-byte URL-safe base64 Fernet key (`python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`). |
| `DATABASE_URL` | **Mandatory** | `postgresql+asyncpg://...` for PostgreSQL or `sqlite+aiosqlite:///./huddlepilot.db` for local dev/testing. |
| `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` | Mandatory for workers/Beat | Not required when running API-only with `process_sync=true` in local dev. |
| `GEMINI_API_KEY` | Mandatory if `AI_PROVIDER=gemini` | Obtain from Google AI Studio. Set `AI_PROVIDER=mock` for offline testing. |
| `OPENAI_API_KEY` | Optional (if `AI_PROVIDER=openai` or `whisper`) | Obtain from OpenAI Platform. |
| `DEEPGRAM_API_KEY` / `ASSEMBLYAI_API_KEY` | Optional (`STT_PROVIDER=mock` works offline) | AssemblyAI or Whisper recommended for Kannada (`kn`) and code-mixed (`kn-en`) audio. |
| `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET` | Optional (only for Google OAuth) | Google Cloud Console -> OAuth 2.0 Client. |
| `MICROSOFT_CLIENT_ID`, `MICROSOFT_CLIENT_SECRET` | Optional (only for Microsoft OAuth) | Azure Portal -> App Registrations. |
| `SMTP_*` | Optional | Only required if email notifications are enabled. |

## Running Commands

```bash
# 1. Install
pip install -r requirements.txt

# 2. Migrate
alembic upgrade head

# 3. Seed demo data (optional)
python scripts/create_admin.py
python scripts/seed_demo_data.py

# 4. Start API
uvicorn app.main:app --host 0.0.0.0 --port 8000

# 5. Start Celery Worker & Beat (separate terminals)
celery -A app.workers.celery_app:celery_app worker --loglevel=info -Q default,meetings,integrations
celery -A app.workers.celery_app:celery_app beat --loglevel=info

# 6. Run Tests
pytest -v
```
