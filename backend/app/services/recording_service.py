import hashlib
import uuid
from pathlib import Path
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.constants import ProcessingStatus
from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.models.audit_log import AuditLog, BackgroundJobRecord
from app.models.recording import RecordingAudioChunk, RecordingSession
from app.models.user import User
from app.schemas.recording import RecordingSessionCreateRequest
from app.services.meeting_service import MeetingService
from app.utils.datetime_utils import utc_now


class RecordingService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.settings = get_settings()
        self.meeting_service = MeetingService(db)

    async def create_session(self, user: User, payload: RecordingSessionCreateRequest) -> RecordingSession:
        meeting = await self.meeting_service.get_meeting_authorized(payload.meeting_id, user.id)
        await self.meeting_service.verify_recording_consent(meeting.id)

        session = RecordingSession(
            meeting_id=meeting.id,
            user_id=user.id,
            status="RECORDING",
            source_type=payload.source_type,
            channels_mode=payload.channels_mode,
            audio_format=payload.audio_format,
            sample_rate=payload.sample_rate,
            started_at=utc_now(),
        )
        self.db.add(session)
        meeting.processing_status = ProcessingStatus.RECORDING.value
        if not meeting.started_at:
            meeting.started_at = utc_now()

        self.db.add(
            AuditLog(
                user_id=user.id,
                team_id=meeting.team_id,
                action="RECORDING_SESSION_STARTED",
                resource_type="recording_session",
                resource_id=str(session.id),
                details={"source_type": payload.source_type, "channels_mode": payload.channels_mode},
            )
        )
        await self.db.flush()
        return session

    async def get_session_authorized(self, session_id: uuid.UUID, user_id: uuid.UUID) -> RecordingSession:
        res = await self.db.execute(select(RecordingSession).where(RecordingSession.id == session_id))
        session = res.scalar_one_or_none()
        if not session:
            raise NotFoundError("Recording session not found.", code="RECORDING_SESSION_NOT_FOUND")
        await self.meeting_service.get_meeting_authorized(session.meeting_id, user_id)
        return session

    async def list_received_chunks(self, session_id: uuid.UUID) -> list[RecordingAudioChunk]:
        res = await self.db.execute(
            select(RecordingAudioChunk)
            .where(RecordingAudioChunk.session_id == session_id)
            .order_by(RecordingAudioChunk.chunk_index.asc())
        )
        return list(res.scalars().all())

    async def pause_session(self, session_id: uuid.UUID, user: User) -> RecordingSession:
        session = await self.get_session_authorized(session_id, user.id)
        if session.status != "RECORDING":
            raise ConflictError("Recording session is not active.", code="INVALID_SESSION_STATE")
        session.status = "PAUSED"
        session.paused_at = utc_now()
        await self.db.flush()
        return session

    async def resume_session(self, session_id: uuid.UUID, user: User) -> RecordingSession:
        session = await self.get_session_authorized(session_id, user.id)
        await self.meeting_service.verify_recording_consent(session.meeting_id)
        if session.status != "PAUSED":
            raise ConflictError("Recording session is not paused.", code="INVALID_SESSION_STATE")
        session.status = "RECORDING"
        session.paused_at = None
        await self.db.flush()
        return session

    async def ingest_chunk(
        self,
        session_id: uuid.UUID,
        user: User,
        chunk_index: int,
        channel: str,
        data: bytes,
        expected_sha256: Optional[str] = None,
        duration_ms: Optional[int] = None,
    ) -> RecordingAudioChunk:
        session = await self.get_session_authorized(session_id, user.id)
        if session.status not in ("RECORDING", "PAUSED"):
            raise ConflictError("Cannot upload chunks to a completed or failed session.", code="SESSION_CLOSED")

        # Re-verify consent on chunk ingestion in case consent was withdrawn mid-meeting
        await self.meeting_service.verify_recording_consent(session.meeting_id)

        if channel not in ("mixed", "mic", "system"):
            raise BadRequestError("Channel must be 'mixed', 'mic', or 'system'.", code="INVALID_CHANNEL")
        if not data:
            raise BadRequestError("Audio chunk is empty.", code="EMPTY_CHUNK")

        digest = hashlib.sha256(data).hexdigest()
        if expected_sha256 and expected_sha256.lower() != digest.lower():
            raise BadRequestError("Audio chunk checksum mismatch.", code="CHECKSUM_MISMATCH")

        # Idempotent check for resumable uploads
        existing_res = await self.db.execute(
            select(RecordingAudioChunk).where(
                RecordingAudioChunk.session_id == session.id,
                RecordingAudioChunk.chunk_index == chunk_index,
                RecordingAudioChunk.channel == channel,
            )
        )
        existing = existing_res.scalar_one_or_none()
        if existing:
            return existing

        chunk_dir = Path(self.settings.LOCAL_STORAGE_PATH) / str(session.meeting_id) / "sessions" / str(session.id) / channel
        chunk_dir.mkdir(parents=True, exist_ok=True)
        chunk_path = chunk_dir / f"{chunk_index:06d}.{session.audio_format}"
        chunk_path.write_bytes(data)

        chunk = RecordingAudioChunk(
            session_id=session.id,
            chunk_index=chunk_index,
            channel=channel,
            size_bytes=len(data),
            checksum_sha256=digest,
            storage_path=str(chunk_path.resolve()),
            duration_ms=duration_ms,
        )
        self.db.add(chunk)
        session.total_chunks += 1
        session.total_bytes += len(data)
        await self.db.flush()
        return chunk

    async def complete_session(self, session_id: uuid.UUID, user: User) -> tuple[RecordingSession, BackgroundJobRecord]:
        session = await self.get_session_authorized(session_id, user.id)
        if session.status == "COMPLETED":
            job_res = await self.db.execute(
                select(BackgroundJobRecord)
                .where(BackgroundJobRecord.resource_id == str(session.meeting_id))
                .order_by(BackgroundJobRecord.created_at.desc())
                .limit(1)
            )
            return session, job_res.scalar_one()

        chunks = await self.list_received_chunks(session.id)
        if not chunks:
            raise BadRequestError("Cannot complete recording session with zero audio chunks.", code="NO_AUDIO_CHUNKS")

        # Assemble primary channel (prefer 'mixed', fallback to 'system' or 'mic')
        primary_channel = "mixed" if any(c.channel == "mixed" for c in chunks) else chunks[0].channel
        ordered_chunks = [c for c in chunks if c.channel == primary_channel]

        out_dir = Path(self.settings.LOCAL_STORAGE_PATH) / str(session.meeting_id)
        out_dir.mkdir(parents=True, exist_ok=True)
        assembled_path = out_dir / f"session_{session.id}.{session.audio_format}"
        with open(assembled_path, "wb") as out_f:
            for c in ordered_chunks:
                p = Path(c.storage_path)
                if p.exists():
                    out_f.write(p.read_bytes())

        session.status = "COMPLETED"
        session.ended_at = utc_now()
        session.storage_url = str(assembled_path.resolve())

        meeting = await self.meeting_service.get_meeting_authorized(session.meeting_id, user.id)
        meeting.recording_url = session.storage_url
        meeting.ended_at = session.ended_at
        meeting.processing_status = ProcessingStatus.UPLOADED.value

        job = BackgroundJobRecord(
            job_type="MEETING_PIPELINE",
            resource_type="meeting",
            resource_id=str(meeting.id),
            status="QUEUED",
            result_metadata={
                "recording_session_id": str(session.id),
                "total_chunks": session.total_chunks,
                "total_bytes": session.total_bytes,
                "channels_mode": session.channels_mode,
            },
        )
        self.db.add(job)
        await self.db.flush()
        return session, job
