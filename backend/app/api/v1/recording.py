import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.recording import (
    RecordingChunkResponse,
    RecordingSessionCreateRequest,
    RecordingSessionResponse,
)
from app.services.meeting_analysis_service import MeetingAnalysisService
from app.services.recording_service import RecordingService
from app.services.transcription_service import TranscriptionService
from app.utils.response import success_response

router = APIRouter(prefix="/recording-sessions", tags=["Recording Sessions (Bot-Free Companion)"])


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a consent-verified recording session")
async def create_recording_session(
    payload: RecordingSessionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    session = await RecordingService(db).create_session(current_user, payload)
    return success_response(
        data=RecordingSessionResponse.model_validate(session).model_dump(mode="json"),
        message="Recording session created.",
    )


@router.get("/{session_id}", summary="Get recording session status and received chunks for resumability")
async def get_recording_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    svc = RecordingService(db)
    session = await svc.get_session_authorized(session_id, current_user.id)
    chunks = await svc.list_received_chunks(session.id)
    return success_response(
        data={
            "session": RecordingSessionResponse.model_validate(session).model_dump(mode="json"),
            "received_chunks": [
                RecordingChunkResponse.model_validate(c).model_dump(mode="json") for c in chunks
            ],
        },
        message="Recording session retrieved.",
    )


@router.post("/{session_id}/pause", summary="Pause an active recording session")
async def pause_recording_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    session = await RecordingService(db).pause_session(session_id, current_user)
    return success_response(
        data=RecordingSessionResponse.model_validate(session).model_dump(mode="json"),
        message="Recording session paused.",
    )


@router.post("/{session_id}/resume", summary="Resume a paused recording session")
async def resume_recording_session(
    session_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    session = await RecordingService(db).resume_session(session_id, current_user)
    return success_response(
        data=RecordingSessionResponse.model_validate(session).model_dump(mode="json"),
        message="Recording session resumed.",
    )


@router.post("/{session_id}/upload", summary="Upload an audio chunk (supports dual mic/system channels and resumable retries)")
async def upload_recording_chunk(
    session_id: uuid.UUID,
    chunk_index: int = Form(..., ge=0),
    channel: str = Form(default="mixed"),
    checksum_sha256: Optional[str] = Form(default=None),
    duration_ms: Optional[int] = Form(default=None),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    raw_bytes = await file.read()
    chunk = await RecordingService(db).ingest_chunk(
        session_id=session_id,
        user=current_user,
        chunk_index=chunk_index,
        channel=channel,
        data=raw_bytes,
        expected_sha256=checksum_sha256,
        duration_ms=duration_ms,
    )
    return success_response(
        data=RecordingChunkResponse.model_validate(chunk).model_dump(mode="json"),
        message="Audio chunk ingested.",
    )


@router.post("/{session_id}/complete", status_code=status.HTTP_202_ACCEPTED, summary="Finalize recording session and initiate transcription")
async def complete_recording_session(
    session_id: uuid.UUID,
    process_sync: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    svc = RecordingService(db)
    session, job = await svc.complete_session(session_id, current_user)
    meeting = await svc.meeting_service.get_meeting_authorized(session.meeting_id, current_user.id)

    if process_sync and session.storage_url:
        from pathlib import Path

        await TranscriptionService(db).transcribe_and_persist(
            meeting_id=meeting.id,
            audio_path=Path(session.storage_url),
            language_hint=meeting.language,
        )
        await MeetingAnalysisService(db).analyze_meeting(meeting.id)
        job.status = "COMPLETED"
    else:
        try:
            from app.workers.meeting_worker import process_meeting_pipeline

            task = process_meeting_pipeline.delay(str(meeting.id), str(job.id))
            job.celery_task_id = task.id
        except Exception:
            pass

    await db.flush()
    return success_response(
        data={
            "session": RecordingSessionResponse.model_validate(session).model_dump(mode="json"),
            "job_id": str(job.id),
            "job_status": job.status,
            "meeting_processing_status": meeting.processing_status,
        },
        message="Recording session completed and queued for processing.",
    )
