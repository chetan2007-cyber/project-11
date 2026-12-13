import uuid
from typing import Optional, Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.notification import Notification


class NotificationRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, notification_id: uuid.UUID) -> Optional[Notification]:
        res = await self.db.execute(select(Notification).where(Notification.id == notification_id))
        return res.scalar_one_or_none()

    async def list_for_user(
        self,
        user_id: uuid.UUID,
        unread_only: bool = False,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[Notification], int]:
        base = select(Notification).where(Notification.user_id == user_id)
        if unread_only:
            base = base.where(Notification.read_at.is_(None))
        total = (await self.db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        items = (
            await self.db.execute(
                base.order_by(Notification.scheduled_at.desc().nulls_last()).offset(offset).limit(limit)
            )
        ).scalars().all()
        return items, total
