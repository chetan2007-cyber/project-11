import uuid
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.meeting import MeetingParticipantResponse, MeetingResponse
from app.schemas.scheduling import (
    CalendarSyncRecordResponse,
    MeetingCancelRequest,
    MeetingRescheduleRequest,
    MeetingScheduleRequest,
)
from app.services.availability_service import AvailabilityService
from app.services.meeting_service import MeetingService
from app.services.scheduler_service import SchedulerService
from app.utils.response import success_response

router = APIRouter(tags=["Meeting Scheduling"])


@router.post("/meetings/schedule", summary="Schedule a meeting from structured input or natural language")
async def schedule_meeting(
    payload: MeetingScheduleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await SchedulerService(db).schedule_meeting(current_user, payload)
    return success_response(data=res, message="Meeting scheduling processed.")


@router.get("/meetings/{meeting_id}/participants", summary="List participants for a meeting")
async def list_meeting_participants(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    svc = MeetingService(db)
    await svc.get_meeting_authorized(meeting_id, current_user.id)
    parts = await svc.repo.list_participants(meeting_id)
    return success_response(
        data=[MeetingParticipantResponse.model_validate(p).model_dump(mode="json") for p in parts],
        message="Meeting participants retrieved.",
    )


@router.get("/meetings/{meeting_id}/sync-status", summary="Get per-participant external calendar sync status")
async def get_meeting_sync_status(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    records = await SchedulerService(db).get_sync_status(meeting_id, current_user.id)
    return success_response(
        data=[CalendarSyncRecordResponse.model_validate(r).model_dump(mode="json") for r in records],
        message="Calendar sync status retrieved.",
    )


@router.post("/meetings/{meeting_id}/reschedule", summary="Reschedule a meeting")
async def reschedule_meeting(
    meeting_id: uuid.UUID,
    payload: MeetingRescheduleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    meeting = await SchedulerService(db).reschedule_meeting(meeting_id, current_user, payload)
    return success_response(
        data=MeetingResponse.model_validate(meeting).model_dump(mode="json"),
        message="Meeting rescheduled.",
    )


@router.post("/meetings/{meeting_id}/cancel", summary="Cancel a scheduled meeting")
async def cancel_meeting(
    meeting_id: uuid.UUID,
    payload: MeetingCancelRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    meeting = await SchedulerService(db).cancel_meeting(meeting_id, current_user, payload)
    return success_response(
        data=MeetingResponse.model_validate(meeting).model_dump(mode="json"),
        message="Meeting cancelled.",
    )


@router.get("/scheduling/availability", summary="Check multi-participant availability for a time window")
async def check_scheduling_availability(
    start_time: datetime = Query(...),
    duration_minutes: int = Query(default=30, ge=10, le=480),
    participant_ids: list[uuid.UUID] = Query(default=[]),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    ids = list(participant_ids)
    if current_user.id not in ids:
        ids.append(current_user.id)
    end_time = start_time + timedelta(minutes=duration_minutes)
    avail_svc = AvailabilityService(db)
    conflicts = await avail_svc.find_conflicts(ids, start_time, end_time)
    alternatives = await avail_svc.suggest_alternatives(ids, start_time, duration_minutes) if conflicts else []
    return success_response(
        data={
            "available": len(conflicts) == 0,
            "conflicts": conflicts,
            "alternatives": alternatives,
        },
        message="Availability checked.",
    )
