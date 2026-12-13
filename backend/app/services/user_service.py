import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import UserRole
from app.core.exceptions import ConflictError, NotFoundError
from app.core.permissions import get_team_membership, require_team_roles
from app.models.team import Team
from app.models.team_membership import TeamMembership
from app.models.user import User
from app.repositories.team_repository import TeamRepository
from app.repositories.user_repository import UserRepository
from app.schemas.team import TeamAddMemberRequest, TeamCreateRequest, TeamMemberResponse, TeamUpdateRequest
from app.schemas.user import UserUpdateRequest


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.team_repo = TeamRepository(db)

    async def update_profile(self, user: User, payload: UserUpdateRequest) -> User:
        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.preferred_language is not None:
            user.preferred_language = payload.preferred_language.value
        if payload.timezone is not None:
            user.timezone = payload.timezone
        if payload.shift_start_time is not None:
            user.shift_start_time = payload.shift_start_time
        if payload.logoff_time is not None:
            user.logoff_time = payload.logoff_time
        if payload.working_days is not None:
            user.working_days = [d for d in payload.working_days if 0 <= d <= 6]
        if payload.notification_preferences is not None:
            user.notification_preferences = payload.notification_preferences
        await self.db.flush()
        return user

    async def create_team(self, user: User, payload: TeamCreateRequest) -> Team:
        team = Team(
            name=payload.name.strip(),
            description=payload.description,
            organization_name=payload.organization_name,
            created_by=user.id,
        )
        await self.team_repo.create_team(team)
        # Creator becomes ADMIN_HR by default
        membership = TeamMembership(
            team_id=team.id,
            user_id=user.id,
            role=UserRole.ADMIN_HR.value,
            is_active=True,
        )
        await self.team_repo.add_membership(membership)
        return team

    async def list_user_teams(self, user_id: uuid.UUID) -> list[Team]:
        return list(await self.team_repo.list_user_teams(user_id))

    async def list_team_members(self, team_id: uuid.UUID, actor_id: uuid.UUID) -> list[TeamMemberResponse]:
        await get_team_membership(self.db, team_id, actor_id)
        rows = await self.team_repo.list_members_with_users(team_id)
        return [
            TeamMemberResponse(
                id=m.id,
                team_id=m.team_id,
                user_id=m.user_id,
                full_name=u.full_name,
                email=u.email,
                role=m.role,
                joined_at=m.joined_at,
                is_active=m.is_active,
            )
            for m, u in rows
        ]

    async def add_team_member(
        self,
        team_id: uuid.UUID,
        actor_id: uuid.UUID,
        payload: TeamAddMemberRequest,
    ) -> TeamMemberResponse:
        await require_team_roles(self.db, team_id, actor_id, [UserRole.ADMIN_HR, UserRole.TEAM_LEAD])
        target_user = await self.user_repo.get_by_id(payload.user_id)
        if not target_user:
            raise NotFoundError("Target user not found.", code="USER_NOT_FOUND")

        existing = await self.team_repo.get_membership(team_id, payload.user_id)
        if existing and existing.is_active:
            raise ConflictError("User is already an active member of this team.", code="ALREADY_MEMBER")

        if existing:
            existing.is_active = True
            existing.role = payload.role.value
            membership = existing
        else:
            membership = TeamMembership(
                team_id=team_id,
                user_id=payload.user_id,
                role=payload.role.value,
                is_active=True,
            )
            await self.team_repo.add_membership(membership)

        return TeamMemberResponse(
            id=membership.id,
            team_id=membership.team_id,
            user_id=target_user.id,
            full_name=target_user.full_name,
            email=target_user.email,
            role=membership.role,
            joined_at=membership.joined_at,
            is_active=membership.is_active,
        )

    async def update_team(
        self,
        team_id: uuid.UUID,
        actor_id: uuid.UUID,
        payload: TeamUpdateRequest,
    ) -> Team:
        await require_team_roles(self.db, team_id, actor_id, [UserRole.ADMIN_HR, UserRole.TEAM_LEAD])
        team = await self.team_repo.get_by_id(team_id)
        if not team:
            raise NotFoundError("Team not found.", code="TEAM_NOT_FOUND")
        if payload.name is not None:
            team.name = payload.name.strip()
        if payload.description is not None:
            team.description = payload.description
        if payload.organization_name is not None:
            team.organization_name = payload.organization_name
        await self.db.flush()
        return team

    async def remove_team_member(
        self,
        team_id: uuid.UUID,
        actor_id: uuid.UUID,
        target_user_id: uuid.UUID,
    ) -> None:
        await require_team_roles(self.db, team_id, actor_id, [UserRole.ADMIN_HR, UserRole.TEAM_LEAD])
        membership = await self.team_repo.get_membership(team_id, target_user_id)
        if not membership or not membership.is_active:
            raise NotFoundError("Active team membership not found.", code="MEMBERSHIP_NOT_FOUND")
        membership.is_active = False
        await self.db.flush()
