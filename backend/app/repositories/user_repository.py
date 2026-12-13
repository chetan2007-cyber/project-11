import uuid
from datetime import datetime
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User, UserSession


class UserRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, user_id: uuid.UUID) -> Optional[User]:
        res = await self.db.execute(select(User).where(User.id == user_id))
        return res.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        res = await self.db.execute(select(User).where(User.email == email.lower().strip()))
        return res.scalar_one_or_none()

    async def create(self, user: User) -> User:
        self.db.add(user)
        await self.db.flush()
        return user

    async def create_session(
        self,
        user_id: uuid.UUID,
        family_id: str,
        refresh_jti: str,
        expires_at: datetime,
        user_agent: Optional[str] = None,
        ip_address: Optional[str] = None,
    ) -> UserSession:
        session = UserSession(
            user_id=user_id,
            family_id=family_id,
            refresh_jti=refresh_jti,
            expires_at=expires_at,
            user_agent=user_agent,
            ip_address=ip_address,
        )
        self.db.add(session)
        await self.db.flush()
        return session

    async def get_session_by_jti(self, refresh_jti: str) -> Optional[UserSession]:
        res = await self.db.execute(select(UserSession).where(UserSession.refresh_jti == refresh_jti))
        return res.scalar_one_or_none()

    async def revoke_session_family(self, family_id: str) -> None:
        await self.db.execute(
            update(UserSession).where(UserSession.family_id == family_id).values(is_revoked=True)
        )

    async def revoke_all_user_sessions(self, user_id: uuid.UUID) -> None:
        await self.db.execute(
            update(UserSession).where(UserSession.user_id == user_id).values(is_revoked=True)
        )
