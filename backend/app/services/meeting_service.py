import uuid
from typing import BinaryIO, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ConsentStatus, ProcessingStatus
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.core.permissions import get_team_membership
from app.models.audit_log import AuditLog, BackgroundJobRecord
from app.models.meeting import Meeting
from app.models.meeting_consent import MeetingConsent
from app.models.meeting_participant import MeetingParticipant
from app.models.transcript_segment import TranscriptSegment
from app.models.user import User
from app.repositories.meeting_repository import MeetingRepository
from app.schemas.meeting import ConsentRecordRequest, MeetingCreateRequest
from app.services.audio_service import AudioService
from app.utils.datetime_utils import utc_now
from app.utils.pagination import PaginatedResult, PaginationParams


class MeetingService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = MeetingRepository(db)
        self.audio_service = AudioService()

    async def create_meeting(self, user: User, payload: MeetingCreateRequest) -> Meeting:
        await get_team_membership(self.db, payload.team_id, user.id)

        meeting = Meeting(
            team_id=payload.team_id,
            title=payload.title.strip(),
            description=payload.description,
            meeting_type=payload.meeting_type.value,
            source=payload.source.value,
            started_at=payload.started_at,
            language=payload.language.value,
            processing_status=ProcessingStatus.CREATED.value,
            created_by=user.id,
        )
        await self.repo.create(meeting)

        creator_included = any(p.user_id == user.id for p in payload.participants)
        if not creator_included:
            await self.repo.add_participant(
                MeetingParticipant(
                    meeting_id=meeting.id,
                    user_id=user.id,
                    display_name=user.full_name,
                    is_presenter=True,
                )
            )

        for p in payload.participants:
            await self.repo.add_participant(
                MeetingParticipant(
                    meeting_id=meeting.id,
                    user_id=p.user_id,
                    display_name=p.display_name,
                    is_presenter=p.is_presenter,
                )
            )

        self.db.add(
            AuditLog(
                user_id=user.id,
                team_id=meeting.team_id,
                action="MEETING_CREATED",
                resource_type="meeting",
                resource_id=str(meeting.id),
            )
        )
        await self.db.flush()
        return meeting

    async def get_meeting_authorized(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> Meeting:
        meeting = await self.repo.get_by_id(meeting_id)
        if not meeting:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")
        await get_team_membership(self.db, meeting.team_id, user_id)
        return meeting

    async def list_meetings(
        self,
        user_id: uuid.UUID,
        team_id: Optional[uuid.UUID],
        pagination: PaginationParams,
    ) -> PaginatedResult[Meeting]:
        if team_id:
            await get_team_membership(self.db, team_id, user_id)
        items, total = await self.repo.list_for_user_teams(
            user_id=user_id,
            team_id=team_id,
            offset=pagination.offset,
            limit=pagination.page_size,
        )
        return PaginatedResult.create(items=list(items), total=total, page=pagination.page, page_size=pagination.page_size)

    async def record_consent(
        self,
        meeting_id: uuid.UUID,
        user: User,
        payload: ConsentRecordRequest,
    ) -> MeetingConsent:
        meeting = await self.get_meeting_authorized(meeting_id, user.id)

        if payload.participant_id:
            participant = await self.repo.get_participant_by_id(payload.participant_id)
            if not participant or participant.meeting_id != meeting.id:
                raise NotFoundError("Meeting participant not found.", code="PARTICIPANT_NOT_FOUND")
        else:
            participant = await self.repo.get_participant_by_user(meeting.id, user.id)
            if not participant:
                participant = await self.repo.add_participant(
                    MeetingParticipant(
                        meeting_id=meeting.id,
                        user_id=user.id,
                        display_name=user.full_name,
                    )
                )

        consent = await self.repo.get_consent(meeting.id, participant.id)
        now = utc_now()
        if not consent:
            consent = MeetingConsent(
                meeting_id=meeting.id,
                participant_id=participant.id,
                consent_status=payload.consent_status.value,
                consent_method=payload.consent_method.value,
                consented_at=now if payload.consent_status == ConsentStatus.GRANTED else None,
                withdrawn_at=now if payload.consent_status == ConsentStatus.WITHDRAWN else None,
            )
            self.db.add(consent)
        else:
            consent.consent_status = payload.consent_status.value
            consent.consent_method = payload.consent_method.value
            if payload.consent_status == ConsentStatus.GRANTED:
                consent.consented_at = now
                consent.withdrawn_at = None
            elif payload.consent_status == ConsentStatus.WITHDRAWN:
                consent.withdrawn_at = now

        self.db.add(
            AuditLog(
                user_id=user.id,
                team_id=meeting.team_id,
                action="MEETING_CONSENT_UPDATED",
                resource_type="meeting",
                resource_id=str(meeting.id),
                details={"participant_id": str(participant.id), "status": payload.consent_status.value},
            )
        )
        await self.db.flush()
        return consent

    async def verify_recording_consent(self, meeting_id: uuid.UUID) -> None:
        consents = await self.repo.list_consents(meeting_id)
        granted = [c for c in consents if c.consent_status == ConsentStatus.GRANTED.value]
        withdrawn_or_declined = [
            c for c in consents if c.consent_status in (ConsentStatus.WITHDRAWN.value, ConsentStatus.DECLINED.value)
        ]
        if withdrawn_or_declined:
            raise ConflictError(
                "Cannot record or process meeting because a participant declined or withdrew consent.",
                code="CONSENT_WITHDRAWN",
            )
        if not granted:
            raise BadRequestError(
                "Recording and audio processing require explicit participant consent.",
                code="CONSENT_REQUIRED",
            )

    async def start_recording(self, meeting_id: uuid.UUID, user: User) -> Meeting:
        meeting = await self.get_meeting_authorized(meeting_id, user.id)
        await self.verify_recording_consent(meeting.id)
        meeting.processing_status = ProcessingStatus.RECORDING.value
        if not meeting.started_at:
            meeting.started_at = utc_now()
        await self.db.flush()
        return meeting

    async def stop_recording(self, meeting_id: uuid.UUID, user: User) -> Meeting:
        meeting = await self.get_meeting_authorized(meeting_id, user.id)
        if meeting.processing_status != ProcessingStatus.RECORDING.value:
            raise BadRequestError("Meeting is not currently recording.", code="NOT_RECORDING")
        meeting.ended_at = utc_now()
        meeting.processing_status = ProcessingStatus.UPLOADED.value
        await self.db.flush()
        return meeting

    async def upload_audio(
        self,
        meeting_id: uuid.UUID,
        user: User,
        file_obj: BinaryIO,
        filename: str,
        content_type: Optional[str],
        declared_size: Optional[int] = None,
    ) -> tuple[Meeting, BackgroundJobRecord]:
        meeting = await self.get_meeting_authorized(meeting_id, user.id)
        await self.verify_recording_consent(meeting.id)

        storage_url, meta = self.audio_service.ingest_upload(
            meeting_id=meeting.id,
            file_obj=file_obj,
            filename=filename,
            content_type=content_type,
            declared_size=declared_size,
        )
        meeting.recording_url = storage_url
        meeting.processing_status = ProcessingStatus.UPLOADED.value

        job = BackgroundJobRecord(
            job_type="MEETING_PIPELINE",
            resource_type="meeting",
            resource_id=str(meeting.id),
            status="QUEUED",
            result_metadata={
                "filename": meta.filename,
                "size_bytes": meta.size_bytes,
                "duration_seconds": meta.duration_seconds,
            },
        )
        self.db.add(job)
        await self.db.flush()
        return meeting, job

    async def get_status(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> dict:
        meeting = await self.get_meeting_authorized(meeting_id, user_id)
        seg_count = await self.repo.count_transcript_segments(meeting.id)
        job_res = await self.db.execute(
            select(BackgroundJobRecord)
            .where(BackgroundJobRecord.resource_id == str(meeting.id))
            .order_by(BackgroundJobRecord.created_at.desc())
            .limit(1)
        )
        latest_job = job_res.scalar_one_or_none()
        return {
            "meeting_id": meeting.id,
            "processing_status": meeting.processing_status,
            "recording_url": meeting.recording_url,
            "segment_count": seg_count,
            "latest_job_status": latest_job.status if latest_job else None,
        }

    async def get_transcript(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> list[TranscriptSegment]:
        await self.get_meeting_authorized(meeting_id, user_id)
        return list(await self.repo.list_transcript_segments(meeting_id))

    async def correct_speaker_mapping(
        self,
        meeting_id: uuid.UUID,
        user_id: uuid.UUID,
        speaker_id: str,
        participant_id: uuid.UUID,
    ) -> int:
        await self.get_meeting_authorized(meeting_id, user_id)
        participant = await self.repo.get_participant_by_id(participant_id)
        if not participant or participant.meeting_id != meeting_id:
            raise NotFoundError("Meeting participant not found.", code="PARTICIPANT_NOT_FOUND")
        participant.speaker_id = speaker_id

        segments = await self.repo.list_transcript_segments(meeting_id)
        updated = 0
        for seg in segments:
            if seg.speaker_id == speaker_id:
                seg.participant_id = participant.id
                updated += 1
        await self.db.flush()
        return updated
