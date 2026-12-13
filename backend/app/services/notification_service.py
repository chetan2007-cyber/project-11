import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import DeliveryStatus, NotificationType
from app.core.exceptions import AuthorizationError, NotFoundError
from app.models.notification import Notification
from app.repositories.notification_repository import NotificationRepository
from app.utils.datetime_utils import utc_now
from app.utils.pagination import PaginatedResult, PaginationParams


class NotificationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = NotificationRepository(db)

    async def create_and_dispatch(
        self,
        user_id: uuid.UUID,
        notification_type: NotificationType,
        title: str,
        message: str,
        language: str = "en",
        team_id: Optional[uuid.UUID] = None,
        metadata: Optional[dict] = None,
    ) -> Notification:
        now = utc_now()
        notif = Notification(
            user_id=user_id,
            team_id=team_id,
            notification_type=notification_type.value,
            title=title,
            message=message,
            language=language,
            scheduled_at=now,
            delivered_at=now,
            delivery_status=DeliveryStatus.DELIVERED.value,
            metadata_json=metadata or {},
        )
        self.db.add(notif)
        await self.db.flush()
        return notif

    async def list_notifications(
        self,
        user_id: uuid.UUID,
        unread_only: bool,
        pagination: PaginationParams,
    ) -> PaginatedResult[Notification]:
        items, total = await self.repo.list_for_user(
            user_id=user_id,
            unread_only=unread_only,
            offset=pagination.offset,
            limit=pagination.page_size,
        )
        return PaginatedResult.create(items=list(items), total=total, page=pagination.page, page_size=pagination.page_size)

    async def mark_read(self, notification_id: uuid.UUID, user_id: uuid.UUID) -> Notification:
        notif = await self.repo.get_by_id(notification_id)
        if not notif:
            raise NotFoundError("Notification not found.", code="NOTIFICATION_NOT_FOUND")
        if notif.user_id != user_id:
            raise AuthorizationError("Cannot access another user's notification.", code="FORBIDDEN")
        notif.read_at = utc_now()
        notif.delivery_status = DeliveryStatus.READ.value
        await self.db.flush()
        return notif

    async def acknowledge(self, notification_id: uuid.UUID, user_id: uuid.UUID) -> Notification:
        notif = await self.repo.get_by_id(notification_id)
        if not notif:
            raise NotFoundError("Notification not found.", code="NOTIFICATION_NOT_FOUND")
        if notif.user_id != user_id:
            raise AuthorizationError("Cannot access another user's notification.", code="FORBIDDEN")
        now = utc_now()
        notif.read_at = notif.read_at or now
        notif.acknowledged_at = now
        notif.delivery_status = DeliveryStatus.ACKNOWLEDGED.value
        await self.db.flush()
        return notif
