import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.notification import NotificationResponse
from app.services.notification_service import NotificationService
from app.utils.pagination import PaginationParams
from app.utils.response import success_response

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", summary="List notifications for current user")
async def list_notifications(
    unread_only: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await NotificationService(db).list_notifications(
        user_id=current_user.id,
        unread_only=unread_only,
        pagination=PaginationParams(page=page, page_size=page_size),
    )
    return success_response(
        data={
            "items": [NotificationResponse.model_validate(n).model_dump(mode="json") for n in res.items],
            "total": res.total,
            "page": res.page,
            "page_size": res.page_size,
            "total_pages": res.total_pages,
        },
        message="Notifications retrieved.",
    )


@router.patch("/{notification_id}/read", summary="Mark a notification as read")
async def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    notif = await NotificationService(db).mark_read(notification_id, current_user.id)
    return success_response(
        data=NotificationResponse.model_validate(notif).model_dump(mode="json"),
        message="Notification marked as read.",
    )


@router.post("/{notification_id}/acknowledge", summary="Acknowledge a notification")
async def acknowledge_notification(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    notif = await NotificationService(db).acknowledge(notification_id, current_user.id)
    return success_response(
        data=NotificationResponse.model_validate(notif).model_dump(mode="json"),
        message="Notification acknowledged.",
    )


@router.patch("/preferences", summary="Update notification preferences for current user")
async def update_notification_preferences(
    preferences: dict,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    current_user.notification_preferences = preferences
    await db.flush()
    return success_response(
        data={"notification_preferences": current_user.notification_preferences},
        message="Notification preferences updated.",
    )
