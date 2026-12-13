import uuid
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.team import Team
from app.models.team_membership import TeamMembership
from app.models.user import User


class TeamRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_team(self, team: Team) -> Team:
        self.db.add(team)
        await self.db.flush()
        return team

    async def get_by_id(self, team_id: uuid.UUID) -> Optional[Team]:
        res = await self.db.execute(select(Team).where(Team.id == team_id))
        return res.scalar_one_or_none()

    async def list_user_teams(self, user_id: uuid.UUID) -> Sequence[Team]:
        stmt = (
            select(Team)
            .join(TeamMembership, TeamMembership.team_id == Team.id)
            .where(TeamMembership.user_id == user_id, TeamMembership.is_active.is_(True))
            .order_by(Team.created_at.desc())
        )
        res = await self.db.execute(stmt)
        return res.scalars().all()

    async def add_membership(self, membership: TeamMembership) -> TeamMembership:
        self.db.add(membership)
        await self.db.flush()
        return membership

    async def get_membership(self, team_id: uuid.UUID, user_id: uuid.UUID) -> Optional[TeamMembership]:
        stmt = select(TeamMembership).where(
            TeamMembership.team_id == team_id,
            TeamMembership.user_id == user_id,
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_members_with_users(self, team_id: uuid.UUID) -> list[tuple[TeamMembership, User]]:
        stmt = (
            select(TeamMembership, User)
            .join(User, User.id == TeamMembership.user_id)
            .where(TeamMembership.team_id == team_id, TeamMembership.is_active.is_(True))
            .order_by(TeamMembership.joined_at.asc())
        )
        res = await self.db.execute(stmt)
        return list(res.all())
