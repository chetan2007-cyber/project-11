from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.audit_log import ReminderSchedule
from app.models.user import User
from app.schemas.reminder import ReminderCreateRequest, ReminderResponse
from app.services.reminder_service import ReminderService
from app.utils.response import success_response

router = APIRouter(prefix="/reminders", tags=["Reminders"])


@router.get("", summary="List user reminders")
async def list_reminders(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await db.execute(
        select(ReminderSchedule)
        .where(ReminderSchedule.user_id == current_user.id)
        .order_by(ReminderSchedule.remind_at.asc())
    )
    items = res.scalars().all()
    return success_response(
        data=[ReminderResponse.model_validate(r).model_dump(mode="json") for r in items],
        message="Reminders retrieved.",
    )


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a custom reminder")
async def create_reminder(
    payload: ReminderCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    rem = ReminderSchedule(
        user_id=current_user.id,
        task_id=payload.task_id,
        meeting_id=payload.meeting_id,
        reminder_type="CUSTOM",
        title=payload.title,
        message=payload.message,
        remind_at=payload.remind_at,
    )
    db.add(rem)
    await db.flush()
    return success_response(
        data=ReminderResponse.model_validate(rem).model_dump(mode="json"),
        message="Reminder created.",
    )


@router.post("/briefing/morning", summary="Trigger morning briefing for current user")
async def trigger_morning_briefing(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    notif = await ReminderService(db).generate_morning_briefing(current_user, force=True)
    return success_response(
        data={"notification_id": str(notif.id) if notif else None, "message": notif.message if notif else None},
        message="Morning briefing generated.",
    )
