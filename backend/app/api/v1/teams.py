import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.team import TeamAddMemberRequest, TeamCreateRequest, TeamResponse, TeamUpdateRequest
from app.services.user_service import UserService
from app.utils.response import success_response

router = APIRouter(prefix="/teams", tags=["Teams"])


@router.get("", summary="List teams the current user belongs to")
async def list_teams(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    teams = await UserService(db).list_user_teams(current_user.id)
    return success_response(
        data=[TeamResponse.model_validate(t).model_dump(mode="json") for t in teams],
        message="Teams retrieved.",
    )


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a new team")
async def create_team(
    payload: TeamCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    team = await UserService(db).create_team(current_user, payload)
    return success_response(
        data=TeamResponse.model_validate(team).model_dump(mode="json"),
        message="Team created successfully.",
    )


@router.get("/{team_id}/members", summary="List active members of a team")
async def list_team_members(
    team_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    members = await UserService(db).list_team_members(team_id, current_user.id)
    return success_response(
        data=[m.model_dump(mode="json") for m in members],
        message="Team members retrieved.",
    )


@router.post("/{team_id}/members", status_code=status.HTTP_201_CREATED, summary="Add a member to a team")
async def add_team_member(
    team_id: uuid.UUID,
    payload: TeamAddMemberRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    member = await UserService(db).add_team_member(team_id, current_user.id, payload)
    return success_response(
        data=member.model_dump(mode="json"),
        message="Team member added successfully.",
    )


@router.patch("/{team_id}", summary="Update team details")
async def update_team(
    team_id: uuid.UUID,
    payload: TeamUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    team = await UserService(db).update_team(team_id, current_user.id, payload)
    return success_response(
        data=TeamResponse.model_validate(team).model_dump(mode="json"),
        message="Team updated successfully.",
    )


@router.delete("/{team_id}/members/{target_user_id}", summary="Remove a member from a team")
async def remove_team_member(
    team_id: uuid.UUID,
    target_user_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await UserService(db).remove_team_member(team_id, current_user.id, target_user_id)
    return success_response(message="Team member removed successfully.")
