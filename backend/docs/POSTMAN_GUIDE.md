# Postman & WebSocket Testing Guide

## Importing into Postman

1. Import `docs/HuddlePilot.postman_collection.json`.
2. Import `docs/HuddlePilot.postman_environment.json` and select **HuddlePilot Local**.
3. Run **Auth -> Register** or **Auth -> Login**; the collection test script automatically saves `access_token` and `refresh_token` into your environment.

## Testing WebSockets

Connect using Postman WebSocket Request or `wscat`:

- **Meeting Stream**: `ws://localhost:8000/ws/meetings/<meeting_id>?token=<access_token>`
- **Voice Stream**: `ws://localhost:8000/ws/voice?token=<access_token>`
  - Send `{"type": "wake_word"}` -> receives `{"event": "LISTENING", "wake_word": "Hey Pilot"}`
  - Send `{"type": "command_text", "text": "Hey Pilot, what are my tasks today?"}`
- **Notifications Stream**: `ws://localhost:8000/ws/notifications?token=<access_token>`

## Common API Error Codes

- `401 UNAUTHORIZED / TOKEN_EXPIRED`: Missing or expired JWT. Call `POST /api/v1/auth/refresh`.
- `403 TEAM_ACCESS_DENIED`: User is not an active member of the requested team.
- `400 CONSENT_REQUIRED`: Audio upload/recording attempted without `GRANTED` participant consent.
- `409 TASK_BLOCKED`: Attempted to complete or schedule a task whose prerequisite tasks are incomplete.
- `409 CIRCULAR_DEPENDENCY`: Dependency would introduce a cycle in the task DAG.
