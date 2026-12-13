import uuid
from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.meeting import Meeting
from app.models.meeting_consent import MeetingConsent
from app.models.meeting_participant import MeetingParticipant
from app.models.team_membership import TeamMembership
from app.models.transcript_segment import TranscriptSegment


class MeetingRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, meeting: Meeting) -> Meeting:
        self.db.add(meeting)
        await self.db.flush()
        return meeting

    async def get_by_id(self, meeting_id: uuid.UUID) -> Optional[Meeting]:
        res = await self.db.execute(select(Meeting).where(Meeting.id == meeting_id))
        return res.scalar_one_or_none()

    async def list_for_user_teams(
        self,
        user_id: uuid.UUID,
        team_id: Optional[uuid.UUID] = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[Meeting], int]:
        base_stmt = (
            select(Meeting)
            .join(TeamMembership, TeamMembership.team_id == Meeting.team_id)
            .where(TeamMembership.user_id == user_id, TeamMembership.is_active.is_(True))
        )
        if team_id:
            base_stmt = base_stmt.where(Meeting.team_id == team_id)

        count_stmt = select(func.count()).select_from(base_stmt.subquery())
        total = (await self.db.execute(count_stmt)).scalar_one()

        items_stmt = base_stmt.order_by(Meeting.created_at.desc()).offset(offset).limit(limit)
        items = (await self.db.execute(items_stmt)).scalars().all()
        return items, total

    async def add_participant(self, participant: MeetingParticipant) -> MeetingParticipant:
        self.db.add(participant)
        await self.db.flush()
        return participant

    async def list_participants(self, meeting_id: uuid.UUID) -> Sequence[MeetingParticipant]:
        res = await self.db.execute(
            select(MeetingParticipant).where(MeetingParticipant.meeting_id == meeting_id)
        )
        return res.scalars().all()

    async def get_participant_by_id(self, participant_id: uuid.UUID) -> Optional[MeetingParticipant]:
        res = await self.db.execute(
            select(MeetingParticipant).where(MeetingParticipant.id == participant_id)
        )
        return res.scalar_one_or_none()

    async def get_participant_by_user(
        self, meeting_id: uuid.UUID, user_id: uuid.UUID
    ) -> Optional[MeetingParticipant]:
        res = await self.db.execute(
            select(MeetingParticipant).where(
                MeetingParticipant.meeting_id == meeting_id,
                MeetingParticipant.user_id == user_id,
            )
        )
        return res.scalar_one_or_none()

    async def get_consent(
        self, meeting_id: uuid.UUID, participant_id: uuid.UUID
    ) -> Optional[MeetingConsent]:
        res = await self.db.execute(
            select(MeetingConsent).where(
                MeetingConsent.meeting_id == meeting_id,
                MeetingConsent.participant_id == participant_id,
            )
        )
        return res.scalar_one_or_none()

    async def list_consents(self, meeting_id: uuid.UUID) -> Sequence[MeetingConsent]:
        res = await self.db.execute(
            select(MeetingConsent).where(MeetingConsent.meeting_id == meeting_id)
        )
        return res.scalars().all()

    async def list_transcript_segments(self, meeting_id: uuid.UUID) -> Sequence[TranscriptSegment]:
        res = await self.db.execute(
            select(TranscriptSegment)
            .where(TranscriptSegment.meeting_id == meeting_id)
            .order_by(TranscriptSegment.start_time.asc())
        )
        return res.scalars().all()

    async def count_transcript_segments(self, meeting_id: uuid.UUID) -> int:
        res = await self.db.execute(
            select(func.count()).select_from(TranscriptSegment).where(TranscriptSegment.meeting_id == meeting_id)
        )
        return res.scalar_one()
