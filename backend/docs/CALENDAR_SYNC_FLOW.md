# Calendar Synchronization & Multi-Participant Scheduling Flow

## Scheduling Workflow (`POST /api/v1/meetings/schedule`)

1. **Parameter Extraction**: Parses structured fields or natural-language prompt (topic, date, time, duration, timezone, team/participants).
2. **Multi-Participant Availability Check**: Queries internal `CalendarEvent` and `Meeting` records across all participants (and external free/busy when OAuth is connected).
3. **Conflict Handling**: If any participant has an overlapping event, returns `status: "CONFLICT"` with conflict details and suggested conflict-free `alternatives`. Never silently overbooks.
4. **Cross-User Internal Propagation**: On confirmation, creates `Meeting`, `MeetingParticipant`, and `MeetingInvitation` records for every invitee, immediately populating their `/api/v1/planner/daily` and `/api/v1/planner/weekly` views, creating `Notification`s, scheduling 30m & 15m `ReminderSchedule`s, and broadcasting `meeting.scheduled` over WebSockets.
5. **External Calendar Sync (Saga / Per-Participant Status)**:
   - Each participant gets a `CalendarSyncRecord` (`PENDING`, `SYNCED`, `FAILED`, or `NOT_AUTHORIZED`).
   - External API failures are recorded accurately (`FAILED` + `error_message`) and never reported as `SYNCED`.
   - Inspect status anytime via `GET /api/v1/meetings/{id}/sync-status`.
