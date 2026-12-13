import uuid
from typing import Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user, get_idempotency_key
from app.core.database import get_db
from app.models.user import User
from app.schemas.meeting import (
    ConsentRecordRequest,
    MeetingConsentResponse,
    MeetingCreateRequest,
    MeetingResponse,
    MeetingStatusResponse,
)
from app.schemas.task import (
    TaskConfirmRequest,
    TaskRejectRequest,
    TaskResponse,
    TaskReviewPatchRequest,
)
from app.schemas.transcript import SpeakerCorrectionRequest, TranscriptSegmentResponse
from app.services.meeting_analysis_service import MeetingAnalysisService
from app.services.meeting_service import MeetingService
from app.services.task_service import TaskService
from app.services.transcription_service import TranscriptionService
from app.utils.pagination import PaginationParams
from app.utils.response import success_response

router = APIRouter(prefix="/meetings", tags=["Meetings"])


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a new meeting")
async def create_meeting(
    payload: MeetingCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    meeting = await MeetingService(db).create_meeting(current_user, payload)
    return success_response(
        data=MeetingResponse.model_validate(meeting).model_dump(mode="json"),
        message="Meeting created successfully.",
    )


@router.get("", summary="List meetings for user's teams")
async def list_meetings(
    team_id: Optional[uuid.UUID] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await MeetingService(db).list_meetings(
        user_id=current_user.id,
        team_id=team_id,
        pagination=PaginationParams(page=page, page_size=page_size),
    )
    return success_response(
        data={
            "items": [MeetingResponse.model_validate(m).model_dump(mode="json") for m in res.items],
            "total": res.total,
            "page": res.page,
            "page_size": res.page_size,
            "total_pages": res.total_pages,
        },
        message="Meetings retrieved.",
    )


@router.get("/{meeting_id}", summary="Get meeting details")
async def get_meeting(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    meeting = await MeetingService(db).get_meeting_authorized(meeting_id, current_user.id)
    return success_response(
        data=MeetingResponse.model_validate(meeting).model_dump(mode="json"),
        message="Meeting retrieved.",
    )


@router.post("/{meeting_id}/consent", summary="Record or update participant recording consent")
async def record_consent(
    meeting_id: uuid.UUID,
    payload: ConsentRecordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    consent = await MeetingService(db).record_consent(meeting_id, current_user, payload)
    return success_response(
        data=MeetingConsentResponse.model_validate(consent).model_dump(mode="json"),
        message="Participant consent recorded.",
    )


@router.post("/{meeting_id}/recording/start", summary="Start meeting recording (requires consent)")
async def start_recording(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    meeting = await MeetingService(db).start_recording(meeting_id, current_user)
    return success_response(
        data=MeetingResponse.model_validate(meeting).model_dump(mode="json"),
        message="Recording started.",
    )


@router.post("/{meeting_id}/recording/stop", summary="Stop meeting recording")
async def stop_recording(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    meeting = await MeetingService(db).stop_recording(meeting_id, current_user)
    return success_response(
        data=MeetingResponse.model_validate(meeting).model_dump(mode="json"),
        message="Recording stopped.",
    )


@router.post("/{meeting_id}/audio", status_code=status.HTTP_202_ACCEPTED, summary="Upload meeting audio for processing")
async def upload_audio(
    meeting_id: uuid.UUID,
    file: UploadFile = File(...),
    process_sync: bool = Query(default=False, description="Process synchronously in local/test environments"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    svc = MeetingService(db)
    meeting, job = await svc.upload_audio(
        meeting_id=meeting_id,
        user=current_user,
        file_obj=file.file,
        filename=file.filename or "recording.wav",
        content_type=file.content_type,
        declared_size=file.size,
    )

    if process_sync:
        audio_path = svc.audio_service.resolve_audio_path(meeting.recording_url)  # type: ignore[arg-type]
        await TranscriptionService(db).transcribe_and_persist(
            meeting_id=meeting.id,
            audio_path=audio_path,
            language_hint=meeting.language,
        )
        await MeetingAnalysisService(db).analyze_meeting(meeting.id)
        job.status = "COMPLETED"
    else:
        # Dispatch Celery task when broker is configured
        try:
            from app.workers.meeting_worker import process_meeting_pipeline

            task = process_meeting_pipeline.delay(str(meeting.id), str(job.id))
            job.celery_task_id = task.id
        except Exception:
            pass

    await db.flush()
    return success_response(
        data={
            "meeting_id": str(meeting.id),
            "job_id": str(job.id),
            "processing_status": meeting.processing_status,
            "job_status": job.status,
        },
        message="Audio uploaded and queued for processing.",
    )


@router.get("/{meeting_id}/status", summary="Get meeting processing status")
async def get_meeting_status(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    status_data = await MeetingService(db).get_status(meeting_id, current_user.id)
    return success_response(
        data=MeetingStatusResponse(**status_data).model_dump(mode="json"),
        message="Meeting status retrieved.",
    )


@router.get("/{meeting_id}/transcript", summary="Get meeting transcript segments")
async def get_transcript(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    segments = await MeetingService(db).get_transcript(meeting_id, current_user.id)
    return success_response(
        data={
            "meeting_id": str(meeting_id),
            "segments": [TranscriptSegmentResponse.model_validate(s).model_dump(mode="json") for s in segments],
        },
        message="Transcript retrieved.",
    )


@router.patch("/{meeting_id}/speakers", summary="Manually map a diarized speaker_id to a participant")
async def correct_speaker(
    meeting_id: uuid.UUID,
    payload: SpeakerCorrectionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    updated_count = await MeetingService(db).correct_speaker_mapping(
        meeting_id=meeting_id,
        user_id=current_user.id,
        speaker_id=payload.speaker_id,
        participant_id=payload.participant_id,
    )
    return success_response(
        data={"updated_segments": updated_count},
        message="Speaker mapping updated.",
    )


@router.get("/{meeting_id}/summary", summary="Get AI-generated meeting summary and intelligence")
async def get_summary(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    meeting = await MeetingService(db).get_meeting_authorized(meeting_id, current_user.id)
    return success_response(
        data={
            "meeting_id": str(meeting.id),
            "summary": meeting.summary,
            "analysis": meeting.analysis_metadata or {},
        },
        message="Meeting summary retrieved.",
    )


# --- Task Review & Confirmation ---


@router.get("/{meeting_id}/tasks/review", summary="List extracted tasks pending review")
async def list_review_tasks(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tasks = await TaskService(db).list_review_tasks(meeting_id, current_user.id)
    return success_response(
        data=[TaskResponse.model_validate(t).model_dump(mode="json") for t in tasks],
        message="Meeting review tasks retrieved.",
    )


@router.patch("/{meeting_id}/tasks/{task_id}/review", summary="Edit an extracted draft task before confirmation")
async def patch_review_task(
    meeting_id: uuid.UUID,
    task_id: uuid.UUID,
    payload: TaskReviewPatchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    task = await TaskService(db).patch_review_task(meeting_id, task_id, current_user, payload)
    return success_response(
        data=TaskResponse.model_validate(task).model_dump(mode="json"),
        message="Draft task updated.",
    )


@router.post("/{meeting_id}/tasks/confirm", summary="Confirm and assign selected extracted tasks")
async def confirm_tasks(
    meeting_id: uuid.UUID,
    payload: TaskConfirmRequest,
    idempotency_key: Optional[str] = Depends(get_idempotency_key),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tasks = await TaskService(db).confirm_tasks(meeting_id, current_user, payload)
    return success_response(
        data=[TaskResponse.model_validate(t).model_dump(mode="json") for t in tasks],
        message="Tasks confirmed and assigned.",
    )


@router.post("/{meeting_id}/tasks/reject", summary="Reject extracted draft tasks")
async def reject_tasks(
    meeting_id: uuid.UUID,
    payload: TaskRejectRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    tasks = await TaskService(db).reject_tasks(meeting_id, current_user, payload)
    return success_response(
        data=[TaskResponse.model_validate(t).model_dump(mode="json") for t in tasks],
        message="Draft tasks rejected.",
    )
