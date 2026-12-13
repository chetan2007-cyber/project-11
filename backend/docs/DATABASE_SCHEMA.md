# Database Schema

All tables use UUID primary keys, UTC timestamps (`DateTime(timezone=True)`), foreign keys, and composite indexes.

## Core Entities

1. **`users` & `user_sessions`**: Profile, timezone, shift hours, working days, notification preferences, Argon2 password hashes, and refresh-token family tracking (`family_id`, `refresh_jti`, `is_revoked`).
2. **`teams` & `team_memberships`**: Team isolation boundary with roles (`ADMIN_HR`, `TEAM_LEAD`, `EMPLOYEE`).
3. **`meetings`, `meeting_participants`, `meeting_consents`, `transcript_segments`**: Meeting lifecycle (`CREATED -> RECORDING -> UPLOADED -> PROCESSING -> REVIEW_REQUIRED -> COMPLETED | FAILED`), explicit consent tracking, and diarized multilingual transcript segments preserving original Kannada (`kn`), English (`en`), and code-mixed (`kn-en`) text.
4. **`tasks`, `task_assignments`, `task_dependencies`**: Unified Task & Planner entity powering task lists, daily/weekly planner, deadlines, collaborative multi-user assignments, and a DAG (`FINISH_TO_START` / `COLLABORATIVE`) with cycle prevention.
5. **`calendar_events` & `integrations`**: Fernet-encrypted OAuth tokens and idempotent calendar event sync (`uq_calendar_user_provider_ext`).
6. **`notifications` & `reminder_schedules`**: Deduplicated proactive reminders and multi-channel notifications.
7. **`voice_profiles` & `voice_sessions`**: Consent-gated voice profile references and bilingual Hey Pilot session history.
8. **`audit_logs`, `background_job_records`, `idempotency_records`**: Compliance audit trail, async job tracking, and idempotent request replay protection.
