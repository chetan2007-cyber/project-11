import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.prompts.presenter_brief import build_presenter_brief_prompt
from app.ai.providers.factory import get_ai_provider
from app.ai.validators.structured_output import PresenterBriefOutput
from app.core.constants import TaskStatus
from app.core.exceptions import AuthorizationError, NotFoundError
from app.core.permissions import get_team_membership
from app.models.meeting import Meeting
from app.models.meeting_participant import MeetingParticipant
from app.models.task import Task
from app.models.user import User


class PresenterService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def generate_presenter_brief(self, meeting_id: uuid.UUID, user: User) -> dict:
        meeting_res = await self.db.execute(select(Meeting).where(Meeting.id == meeting_id))
        meeting = meeting_res.scalar_one_or_none()
        if not meeting:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")

        await get_team_membership(self.db, meeting.team_id, user.id)

        part_res = await self.db.execute(
            select(MeetingParticipant).where(
                MeetingParticipant.meeting_id == meeting_id,
                MeetingParticipant.user_id == user.id,
            )
        )
        participant = part_res.scalar_one_or_none()
        if not participant or not participant.is_presenter:
            raise AuthorizationError(
                "Only an authorized presenter for this meeting can access the presenter brief.",
                code="NOT_PRESENTER",
            )

        # Fetch real database context: previous team meetings & outstanding tasks
        prev_meetings_res = await self.db.execute(
            select(Meeting)
            .where(Meeting.team_id == meeting.team_id, Meeting.id != meeting.id, Meeting.summary.is_not(None))
            .order_by(Meeting.created_at.desc())
            .limit(3)
        )
        prev_meetings = list(prev_meetings_res.scalars().all())

        tasks_res = await self.db.execute(
            select(Task)
            .where(
                Task.team_id == meeting.team_id,
                Task.status.in_([TaskStatus.ASSIGNED.value, TaskStatus.IN_PROGRESS.value, TaskStatus.BLOCKED.value]),
            )
            .order_by(Task.deadline.asc().nulls_last())
            .limit(20)
        )
        tasks = list(tasks_res.scalars().all())

        context = {
            "meeting": {"title": meeting.title, "description": meeting.description},
            "previous_meetings": [
                {"title": pm.title, "summary": pm.summary, "metadata": pm.analysis_metadata}
                for pm in prev_meetings
            ],
            "outstanding_tasks": [
                {"id": str(t.id), "title": t.title, "status": t.status, "priority": t.priority}
                for t in tasks
            ],
        }

        provider = get_ai_provider()
        brief = await provider.generate_structured(
            system_prompt=build_presenter_brief_prompt(user.preferred_language),
            user_prompt=f"Generate presenter brief from real DB state:\n{context}",
            schema_cls=PresenterBriefOutput,
        )

        # Ensure outstanding_tasks reflects actual DB tasks
        if not brief.outstanding_tasks:
            brief.outstanding_tasks = context["outstanding_tasks"]
        if not brief.previous_meeting_outcomes and prev_meetings:
            brief.previous_meeting_outcomes = [pm.summary or pm.title for pm in prev_meetings]

        return {
            "meeting_id": str(meeting.id),
            "language": user.preferred_language,
            "brief": brief.model_dump(mode="json"),
        }
