import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.core.exceptions import NotFoundError
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserResponse, UserUpdateRequest
from app.services.user_service import UserService
from app.utils.response import success_response

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", summary="Get current user profile")
async def get_my_profile(current_user: User = Depends(get_current_user)) -> dict:
    return success_response(
        data=UserResponse.model_validate(current_user).model_dump(mode="json"),
        message="User profile retrieved.",
    )


@router.patch("/me", summary="Update current user profile")
async def update_my_profile(
    payload: UserUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    updated = await UserService(db).update_profile(current_user, payload)
    return success_response(
        data=UserResponse.model_validate(updated).model_dump(mode="json"),
        message="User profile updated.",
    )


@router.get("/{user_id}", summary="Get user profile by ID")
async def get_user_by_id(
    user_id: uuid.UUID,
    _: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    target = await UserRepository(db).get_by_id(user_id)
    if not target:
        raise NotFoundError("User not found.", code="USER_NOT_FOUND")
    return success_response(
        data=UserResponse.model_validate(target).model_dump(mode="json"),
        message="User retrieved.",
    )
