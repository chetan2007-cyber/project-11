# Security & Privacy Controls

- **Authentication**: Argon2id password hashing, short-lived JWT access tokens, refresh-token rotation with reuse detection (revokes entire token family on replay), and signed password-reset tokens.
- **Authorization**: RBAC (`ADMIN_HR`, `TEAM_LEAD`, `EMPLOYEE`) + strict team-membership isolation on every meeting, transcript, task, recording session, and sync-status endpoint.
- **OAuth & Secrets**: Fernet encryption for stored Google/Microsoft OAuth tokens, signed OAuth `state` validation, Microsoft webhook `clientState` verification, and automatic secret redaction in JSON logs.
- **Consent & Biometrics**: Recording/chunk ingestion requires active `GRANTED` consent and halts immediately if consent is `WITHDRAWN` or `DECLINED`. Voice profiles require explicit consent (`VoiceProfile.consent_granted`).
- **AI Safety**: Strict Pydantic output validation, team-membership sanitization of AI-extracted assignees, `PENDING_REVIEW` human-approval gate, and an allowlisted `ActionRouterService` (no arbitrary AI code/SQL/shell execution).
