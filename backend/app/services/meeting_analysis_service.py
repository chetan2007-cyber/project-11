import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.prompts.meeting_summary import build_meeting_intelligence_system_prompt
from app.ai.providers.factory import get_ai_provider
from app.ai.validators.structured_output import (
    MeetingIntelligenceOutput,
    sanitize_extracted_assignees,
)
from app.core.constants import ProcessingStatus
from app.models.meeting import Meeting
from app.repositories.meeting_repository import MeetingRepository
from app.repositories.team_repository import TeamRepository
from app.services.task_extraction_service import TaskExtractionService


class MeetingAnalysisService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.meeting_repo = MeetingRepository(db)
        self.team_repo = TeamRepository(db)
        self.task_extraction = TaskExtractionService(db)

    async def analyze_meeting(self, meeting_id: uuid.UUID) -> MeetingIntelligenceOutput:
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting:
            raise ValueError(f"Meeting {meeting_id} not found")

        segments = await self.meeting_repo.list_transcript_segments(meeting.id)
        members = await self.team_repo.list_members_with_users(meeting.team_id)
        valid_member_ids = {u.id for _, u in members}

        roster_lines = [f"- {u.full_name} (id={u.id}, role={m.role})" for m, u in members]
        transcript_lines = [
            f"[seg:{seg.id}] ({seg.start_time:.1f}s-{seg.end_time:.1f}s) {seg.speaker_id} [{seg.language}]: {seg.original_text}"
            for seg in segments
        ]

        user_prompt = (
            f"Meeting Title: {meeting.title}\n"
            f"Team Roster:\n" + "\n".join(roster_lines) + "\n\n"
            f"Transcript:\n" + "\n".join(transcript_lines)
        )
        system_prompt = build_meeting_intelligence_system_prompt(meeting.language)

        provider = get_ai_provider()
        output = await provider.generate_structured(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            schema_cls=MeetingIntelligenceOutput,
        )
        output = sanitize_extracted_assignees(output, valid_member_ids)

        meeting.summary = output.meeting_summary
        meeting.analysis_metadata = {
            "important_discussions": output.important_discussions,
            "key_decisions": [d.model_dump(mode="json") for d in output.key_decisions],
            "follow_up_meetings": [f.model_dump(mode="json") for f in output.follow_up_meetings],
            "unresolved_questions": output.unresolved_questions,
            "risks_and_blockers": output.risks_and_blockers,
        }

        drafts = await self.task_extraction.persist_draft_tasks(
            meeting=meeting,
            draft_tasks=output.draft_tasks,
            created_by=meeting.created_by,
        )

        # Persist AI-detected follow-up meetings as SchedulingRequest proposals (requiring confirmation)
        if output.follow_up_meetings:
            from app.models.scheduling import SchedulingRequest

            for fm in output.follow_up_meetings:
                self.db.add(
                    SchedulingRequest(
                        organizer_id=meeting.created_by,
                        team_id=meeting.team_id,
                        parsed_topic=fm.title,
                        proposed_start=fm.proposed_datetime,
                        status="PENDING_CONFIRMATION",
                    )
                )

        meeting.processing_status = (
            ProcessingStatus.REVIEW_REQUIRED.value if drafts else ProcessingStatus.COMPLETED.value
        )
        await self.db.flush()
        return output
