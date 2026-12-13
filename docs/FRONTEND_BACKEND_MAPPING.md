# Frontend-to-Backend Integration Mapping

| Frontend Page / Component | Backend Endpoint | Method | Auth | Status |
|---|---|---|---|---|
| `components/auth/AuthModal.tsx` | `/api/v1/auth/register`, `/api/v1/auth/login`, `/api/v1/auth/logout` | POST | Public / Bearer | Connected |
| `lib/api/client.ts` | `/api/v1/auth/refresh` | POST | Refresh Token | Connected (auto-retry on 401) |
| `components/shell/AppShell.tsx` | `/api/v1/users/me`, `/api/v1/teams`, `/api/v1/teams/{id}/members` | GET | Bearer | Connected |
| `components/shell/AppShell.tsx` | `/ws/notifications` | WebSocket | `?token=<jwt>` | Connected |
| `app/page.tsx` (Dashboard) | `/api/v1/tasks`, `/api/v1/meetings`, `/api/v1/notifications` | GET | Bearer | Connected via store hydration |
| `app/tasks/page.tsx` & `PlannerView.tsx` | `/api/v1/tasks`, `/api/v1/tasks/{id}`, `/api/v1/tasks/{id}/complete` | GET/POST/PATCH/DELETE | Bearer | Connected |
| `components/meetings/RecordTab.tsx` | `/api/v1/meetings`, `/api/v1/meetings/{id}/consent`, `/api/v1/meetings/{id}/audio` | POST | Bearer | Connected |
| `components/meetings/TranscriptsTab.tsx` | `/api/v1/meetings/{id}/transcript`, `/api/v1/meetings/{id}/tasks/review`, `/api/v1/meetings/{id}/tasks/confirm` | GET/PATCH/POST | Bearer | Connected |
| `components/meetings/ScheduleTab.tsx` | `/api/v1/meetings/schedule`, `/api/v1/meetings/{id}/sync-status` | POST/GET | Bearer | Connected |
| `components/assistant/ChatCard.tsx` | `/api/v1/voice/command` | POST | Bearer | Connected |
| `components/settings/IntegrationsTab.tsx` | `/api/v1/integrations`, `/api/v1/integrations/google/connect`, `/api/v1/integrations/microsoft/connect` | GET/DELETE | Bearer | Connected (OAuth credentials required for live sync) |
| `components/settings/PreferencesTab.tsx` | `/api/v1/users/me` | PATCH | Bearer | Connected |
