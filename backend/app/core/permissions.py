import uuid
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import UserRole
from app.core.exceptions import AuthorizationError
from app.models.team_membership import TeamMembership


async def get_team_membership(
    db: AsyncSession,
    team_id: uuid.UUID,
    user_id: uuid.UUID,
) -> TeamMembership:
    stmt = select(TeamMembership).where(
        TeamMembership.team_id == team_id,
        TeamMembership.user_id == user_id,
        TeamMembership.is_active.is_(True),
    )
    result = await db.execute(stmt)
    membership = result.scalar_one_or_none()
    if membership is None:
        raise AuthorizationError(
            "You do not have access to this team's resources.",
            code="TEAM_ACCESS_DENIED",
        )
    return membership


async def require_team_roles(
    db: AsyncSession,
    team_id: uuid.UUID,
    user_id: uuid.UUID,
    allowed_roles: Iterable[UserRole],
) -> TeamMembership:
    membership = await get_team_membership(db, team_id, user_id)
    if UserRole(membership.role) not in set(allowed_roles):
        raise AuthorizationError(
            "Your team role does not permit this operation.",
            code="INSUFFICIENT_ROLE",
            details={"required_roles": [r.value for r in allowed_roles]},
        )
    return membership
