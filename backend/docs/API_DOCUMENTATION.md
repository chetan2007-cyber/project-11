# API Documentation

Interactive Swagger UI is available at `/docs` and ReDoc at `/redoc`.

## Response Envelope

**Success**:
```json
{
  "success": true,
  "message": "Task completion processed.",
  "data": {},
  "meta": { "request_id": "uuid" }
}
```

**Error**:
```json
{
  "success": false,
  "message": "You do not have access to this team's resources.",
  "error": { "code": "TEAM_ACCESS_DENIED", "details": {} },
  "meta": { "request_id": "uuid" }
}
```

## Endpoint Groups (`/api/v1`)

- **Health**: `GET /health`, `GET /ready`
- **Auth**: `POST /auth/register`, `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/me`
- **Users & Teams**: `GET /users/me`, `PATCH /users/me`, `GET /teams`, `POST /teams`, `GET /teams/{id}/members`, `POST /teams/{id}/members`
- **Meetings**: `POST /meetings`, `GET /meetings`, `GET /meetings/{id}`, `POST /meetings/{id}/consent`, `POST /meetings/{id}/recording/start`, `POST /meetings/{id}/recording/stop`, `POST /meetings/{id}/audio`, `GET /meetings/{id}/status`, `GET /meetings/{id}/transcript`, `PATCH /meetings/{id}/speakers`, `GET /meetings/{id}/summary`, `GET /meetings/{id}/presenter-brief`
- **Task Review**: `GET /meetings/{id}/tasks/review`, `PATCH /meetings/{id}/tasks/{task_id}/review`, `POST /meetings/{id}/tasks/confirm`, `POST /meetings/{id}/tasks/reject`
- **Tasks**: `POST /tasks`, `GET /tasks`, `GET /tasks/{id}`, `PATCH /tasks/{id}`, `DELETE /tasks/{id}`, `POST /tasks/{id}/complete`, `GET /tasks/{id}/dependencies`, `POST /tasks/{id}/dependencies/{predecessor_id}`
- **Planner**: `GET /planner/daily`, `GET /planner/weekly`, `GET /planner/upcoming`, `GET /planner/availability`, `PATCH /planner/tasks/{id}/schedule`
- **Reminders**: `GET /reminders`, `POST /reminders`, `POST /reminders/briefing/morning`
- **Voice (Hey Pilot)**: `POST /voice/command`, `POST /voice/execute`, `POST /voice/speech-to-text`, `POST /voice/text-to-speech`, `GET /voice/history`
- **Notifications**: `GET /notifications`, `PATCH /notifications/{id}/read`, `POST /notifications/{id}/acknowledge`
- **Integrations & Webhooks**: `GET /integrations`, `GET /integrations/google/connect`, `GET /integrations/google/callback`, `GET /integrations/microsoft/connect`, `GET /integrations/microsoft/callback`, `DELETE /integrations/{provider}`, `POST /webhooks/google`, `POST /webhooks/microsoft`
