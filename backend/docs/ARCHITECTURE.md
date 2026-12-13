# HuddlePilot Architecture

## Layered Modular Design

- **`app/api/v1/`**: FastAPI routers, request/response serialization, dependency injection, rate limiting, and standardized JSON envelopes.
- **`app/services/`**: Business logic decoupled from HTTP transport and external providers (Auth, Users/Teams, Meetings, Audio, Transcription, Diarization, Speaker Matching, Meeting Analysis, Task Extraction, Dependency DAG, Planner, Calendar, Reminders, Notifications, Voice Commands, TTS, Presenter).
- **`app/repositories/`**: Async SQLAlchemy 2.0 data-access layer enforcing team-level isolation.
- **`app/models/`**: Normalized PostgreSQL models with UUID primary keys, UTC timestamps, JSONB metadata, composite indexes, and optimistic locking (`version`).
- **`app/ai/`**: Provider-agnostic LLM interface (`GeminiAIProvider`, `OpenAIProvider`, `MockAIProvider`) with strict Pydantic v2 structured output validation and assignee-hallucination sanitization.
- **`app/speech/`**: Provider-agnostic STT interface (`DeepgramSpeechProvider`, `AssemblyAISpeechProvider`, `WhisperSpeechProvider`, `MockSpeechProvider`) with Kannada/English/code-mixed language detection and speaker-label normalization.
- **`app/integrations/`**: OAuth 2.0 & API clients for Google (Calendar, Meet v2) and Microsoft (Graph Calendar, Teams OnlineMeetings) with Fernet-encrypted token storage.
- **`app/workers/`**: Celery + Celery Beat asynchronous workers for meeting audio pipelines, calendar sync, morning briefings, meeting reminders, pre-logoff warnings, and weekly wrap-ups.
- **`app/websockets/`**: Authenticated WebSockets (`/ws/meetings/{id}`, `/ws/voice`, `/ws/notifications`) with Redis Pub/Sub cross-worker fan-out.
