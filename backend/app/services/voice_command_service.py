import uuid
from datetime import timedelta
from typing import Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.prompts.intent_classification import build_intent_classification_prompt
from app.ai.providers.factory import get_ai_provider
from app.ai.validators.structured_output import IntentClassificationOutput
from app.core.constants import TaskStatus, VoiceIntent
from app.models.audit_log import ReminderSchedule
from app.models.user import User
from app.models.voice_session import VoiceSession
from app.repositories.planner_repository import PlannerRepository
from app.repositories.task_repository import TaskRepository
from app.schemas.scheduling import MeetingScheduleRequest
from app.services.planner_service import PlannerService
from app.services.scheduler_service import SchedulerService
from app.services.task_service import TaskService
from app.speech.language_detection import detect_segment_language
from app.utils.datetime_utils import utc_now


class VoiceCommandService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.task_repo = TaskRepository(db)
        self.task_service = TaskService(db)
        self.planner_repo = PlannerRepository(db)
        self.planner_service = PlannerService(db)

    async def process_text_command(
        self,
        user: User,
        text: str,
        language_hint: Optional[str] = None,
        session_id: Optional[uuid.UUID] = None,
        confirmed: bool = False,
    ) -> dict[str, Any]:
        # Strip logical wake word if present
        cleaned = text.strip()
        for wake in ("hey pilot,", "hey pilot", "ಹೇ ಪೈಲಟ್"):
            if cleaned.lower().startswith(wake):
                cleaned = cleaned[len(wake):].strip(" ,.")

        detected_lang = language_hint or detect_segment_language(cleaned, hint=user.preferred_language)
        if detected_lang == "kn-en":
            detected_lang = "kn" if user.preferred_language == "kn" else "en"

        provider = get_ai_provider()
        classification = await provider.generate_structured(
            system_prompt=build_intent_classification_prompt(),
            user_prompt=cleaned,
            schema_cls=IntentClassificationOutput,
        )

        result = await self._execute_intent(
            user=user,
            intent=classification.intent,
            entities=classification.entities,
            raw_text=cleaned,
            language=detected_lang,
            confirmed=confirmed,
        )

        # Persist or update voice session
        session = None
        if session_id:
            res = await self.db.execute(
                select(VoiceSession).where(VoiceSession.id == session_id, VoiceSession.user_id == user.id)
            )
            session = res.scalar_one_or_none()
        if not session:
            session = VoiceSession(user_id=user.id, language=detected_lang)
            self.db.add(session)

        session.last_intent = classification.intent.value
        session.last_transcript = text[:1024]
        session.last_response = result["response_text"][:1024]
        session.last_activity_at = utc_now()
        await self.db.flush()

        return {
            "session_id": str(session.id),
            "intent": classification.intent.value,
            "confidence": classification.confidence,
            "language": detected_lang,
            **result,
        }

    async def execute_intent_direct(
        self,
        user: User,
        intent_name: str,
        entities: dict[str, Any],
        language: str = "en",
        confirmed: bool = True,
    ) -> dict[str, Any]:
        try:
            intent = VoiceIntent(intent_name)
        except ValueError:
            intent = VoiceIntent.UNKNOWN
        return await self._execute_intent(
            user=user,
            intent=intent,
            entities=entities,
            raw_text=entities.get("raw_text", ""),
            language=language,
            confirmed=confirmed,
        )

    async def _execute_intent(
        self,
        user: User,
        intent: VoiceIntent,
        entities: dict[str, Any],
        raw_text: str,
        language: str,
        confirmed: bool,
    ) -> dict[str, Any]:
        is_kn = language == "kn"

        if intent == VoiceIntent.QUERY_SCHEDULE or intent == VoiceIntent.GET_PENDING_TASKS:
            daily = await self.planner_service.get_daily_planner(user)
            count = len(daily.todays_tasks)
            titles = ", ".join(t["title"] for t in daily.todays_tasks[:3])
            if is_kn:
                msg = (
                    f"ಇವತ್ತು ನಿಮಗೆ {count} ಕೆಲಸಗಳಿವೆ: {titles}."
                    if count
                    else "ಇವತ್ತು ನಿಮಗೆ ಯಾವುದೇ ಬಾಕಿ ಕೆಲಸಗಳಿಲ್ಲ."
                )
            else:
                msg = f"You have {count} tasks today: {titles}." if count else "You have no pending tasks today."
            return {"status": "EXECUTED", "response_text": msg, "data": {"tasks": daily.todays_tasks}}

        if intent == VoiceIntent.GET_NEXT_TASK:
            tasks = await self.task_repo.list_user_actionable_tasks(user.id, include_blocked=False)
            if not tasks:
                msg = "ನಿಮ್ಮ ಮುಂದಿನ ಯಾವುದೇ ಕೆಲಸ ಬಾಕಿ ಇಲ್ಲ." if is_kn else "You have no actionable tasks queued."
                return {"status": "EXECUTED", "response_text": msg, "data": {"next_task": None}}
            nxt = tasks[0]
            msg = (
                f"ನಿಮ್ಮ ಮುಂದಿನ ಕೆಲಸ: {nxt.title}."
                if is_kn
                else f"Your next task is {nxt.title}."
            )
            return {"status": "EXECUTED", "response_text": msg, "data": {"next_task": {"id": str(nxt.id), "title": nxt.title}}}

        if intent == VoiceIntent.COMPLETE_TASK:
            tasks = list(await self.task_repo.list_user_actionable_tasks(user.id, include_blocked=False))
            query = (entities.get("task_query") or raw_text or "").lower()
            matches = [t for t in tasks if any(w in t.title.lower() for w in query.split() if len(w) > 2)]
            if not matches and len(tasks) == 1 and ("task" in query or "ಕೆಲಸ" in query):
                matches = tasks

            if not matches:
                msg = (
                    "ನಿಮ್ಮ ಯಾವ ಕೆಲಸವನ್ನು complete ಮಾಡಬೇಕೆಂದು ಸ್ಪಷ್ಟವಾಗಿ ತಿಳಿಸಿ."
                    if is_kn
                    else "I could not find a matching active task to complete. Please specify the task name."
                )
                return {"status": "NOT_FOUND", "response_text": msg, "data": {}}

            if len(matches) > 1 and not confirmed:
                options = [{"id": str(m.id), "title": m.title} for m in matches[:5]]
                msg = (
                    f"ಒಂದಕ್ಕಿಂತ ಹೆಚ್ಚು ಕೆಲಸಗಳು ಹೊಂದಿಕೆಯಾಗುತ್ತಿವೆ: {', '.join(m['title'] for m in options)}. ದಯವಿಟ್ಟು ಖಚಿತಪಡಿಸಿ."
                    if is_kn
                    else f"Multiple tasks match your request: {', '.join(m['title'] for m in options)}. Please clarify which one to complete."
                )
                return {"status": "CLARIFICATION_REQUIRED", "response_text": msg, "data": {"candidates": options}}

            target = matches[0]
            comp = await self.task_service.complete_task(target.id, user)
            next_t = comp.get("next_task")
            if is_kn:
                msg = f"ಚೆನ್ನಾಗಿದೆ! '{target.title}' ಕೆಲಸ complete ಆಗಿದೆ."
                if next_t:
                    msg += f" ನಿಮ್ಮ ಮುಂದಿನ ಕೆಲಸ: '{next_t.title}'."
            else:
                msg = f"Great! Your task '{target.title}' is complete."
                if next_t:
                    msg += f" Your next task is '{next_t.title}'."
            return {
                "status": "EXECUTED",
                "response_text": msg,
                "data": {
                    "completed_task_id": str(target.id),
                    "unlocked_count": len(comp.get("unlocked_tasks", [])),
                    "next_task": {"id": str(next_t.id), "title": next_t.title} if next_t else None,
                },
            }

        if intent == VoiceIntent.ADD_REMINDER:
            remind_at = utc_now() + timedelta(hours=1)
            reminder = ReminderSchedule(
                user_id=user.id,
                reminder_type="VOICE_REMINDER",
                title="Voice Reminder",
                message=raw_text or "Scheduled reminder",
                remind_at=remind_at,
                dedup_key=f"voice-{user.id}-{uuid.uuid4()}",
            )
            self.db.add(reminder)
            await self.db.flush()
            msg = (
                "ನಿಮ್ಮ ರಿಮೈಂಡರ್ ಅನ್ನು ಸೇವ್ ಮಾಡಲಾಗಿದೆ."
                if is_kn
                else "Your reminder has been scheduled."
            )
            return {"status": "EXECUTED", "response_text": msg, "data": {"reminder_id": str(reminder.id)}}

        if intent in (VoiceIntent.SCHEDULE_MEETING, VoiceIntent.CREATE_FOLLOWUP_MEETING):
            sched_svc = SchedulerService(self.db)
            sched_res = await sched_svc.schedule_meeting(
                user,
                MeetingScheduleRequest(
                    prompt=raw_text or entities.get("prompt"),
                    timezone=user.timezone,
                    confirm=True,
                ),
            )
            if sched_res["status"] == "SCHEDULED":
                msg = (
                    f"ಮೀಟಿಂಗ್ '{sched_res['title']}' ನಿಗದಿಯಾಗಿದೆ."
                    if is_kn
                    else f"Meeting '{sched_res['title']}' has been scheduled for {sched_res['participant_count']} participants."
                )
            elif sched_res["status"] == "CONFLICT":
                msg = (
                    "ಕೆಲವು ಸದಸ್ಯರಿಗೆ ಸಮಯದ ತೊಂದರೆ ಇದೆ. ಪರ್ಯಾಯ ಸಮಯವನ್ನು ಆಯ್ಕೆಮಾಡಿ."
                    if is_kn
                    else "There is a scheduling conflict for some participants. Please review the suggested alternative slots."
                )
            else:
                msg = "Meeting scheduling requires confirmation."
            return {"status": sched_res["status"], "response_text": msg, "data": sched_res}

        if intent == VoiceIntent.QUERY_NEXT_MEETING:
            now = utc_now()
            meetings = await self.planner_repo.get_user_meetings_in_range(user.id, now, now + timedelta(days=7))
            if not meetings:
                msg = "ಮುಂದಿನ 7 ದಿನಗಳಲ್ಲಿ ಯಾವುದೇ ಮೀಟಿಂಗ್ ಇಲ್ಲ." if is_kn else "You have no upcoming meetings in the next 7 days."
                return {"status": "EXECUTED", "response_text": msg, "data": {"meeting": None}}
            m = meetings[0]
            msg = (
                f"ನಿಮ್ಮ ಮುಂದಿನ ಮೀಟಿಂಗ್: {m.title}."
                if is_kn
                else f"Your next meeting is '{m.title}' at {m.started_at.isoformat()}."
            )
            return {"status": "EXECUTED", "response_text": msg, "data": {"meeting": {"id": str(m.id), "title": m.title}}}

        msg = (
            "ಕ್ಷಮಿಸಿ, ನಿಮ್ಮ ಆದೇಶವನ್ನು ಅರ್ಥಮಾಡಿಕೊಳ್ಳಲು ಸಾಧ್ಯವಾಗಲಿಲ್ಲ."
            if is_kn
            else "Sorry, I did not understand that command. Try asking about your tasks, schedule, or reminders."
        )
        return {"status": "UNKNOWN_INTENT", "response_text": msg, "data": {}}

    async def get_history(self, user_id: uuid.UUID, limit: int = 20) -> list[VoiceSession]:
        res = await self.db.execute(
            select(VoiceSession)
            .where(VoiceSession.user_id == user_id)
            .order_by(VoiceSession.last_activity_at.desc())
            .limit(limit)
        )
        return list(res.scalars().all())
