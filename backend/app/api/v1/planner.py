import uuid
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.planner import TaskSchedulePatchRequest
from app.schemas.task import TaskResponse
from app.services.planner_service import PlannerService
from app.utils.response import success_response

router = APIRouter(prefix="/planner", tags=["Planner"])


@router.get("/daily", summary="Get daily planner for authenticated user")
async def get_daily_planner(
    target_date: Optional[date] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    daily = await PlannerService(db).get_daily_planner(current_user, target_date)
    return success_response(data=daily.model_dump(mode="json"), message="Daily planner retrieved.")


@router.get("/weekly", summary="Get Monday-to-Sunday weekly planner")
async def get_weekly_planner(
    reference_date: Optional[date] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    weekly = await PlannerService(db).get_weekly_planner(current_user, reference_date)
    return success_response(data=weekly.model_dump(mode="json"), message="Weekly planner retrieved.")


@router.get("/upcoming", summary="Get upcoming tasks and deadlines")
async def get_upcoming(
    days: int = Query(default=7, ge=1, le=30),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    items = await PlannerService(db).get_upcoming(current_user, days)
    return success_response(data=items, message="Upcoming items retrieved.")


@router.get("/availability", summary="Get available working time slots")
async def get_availability(
    target_date: Optional[date] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    avail = await PlannerService(db).get_availability(current_user, target_date)
    return success_response(data=avail, message="Availability retrieved.")


@router.patch("/tasks/{task_id}/schedule", summary="Schedule or override a task time block")
async def schedule_task(
    task_id: uuid.UUID,
    payload: TaskSchedulePatchRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    task = await PlannerService(db).schedule_task(current_user, task_id, payload)
    return success_response(
        data=TaskResponse.model_validate(task).model_dump(mode="json"),
        message="Task schedule updated.",
    )
