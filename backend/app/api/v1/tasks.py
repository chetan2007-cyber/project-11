import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.constants import DependencyType
from app.core.database import get_db
from app.models.user import User
from app.repositories.task_repository import TaskRepository
from app.schemas.task import (
    TaskCreateRequest,
    TaskDependencyResponse,
    TaskResponse,
    TaskUpdateRequest,
)
from app.services.dependency_service import DependencyService
from app.services.task_service import TaskService
from app.utils.pagination import PaginationParams
from app.utils.response import success_response

router = APIRouter(prefix="/tasks", tags=["Tasks"])


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a new task")
async def create_task(
    payload: TaskCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    task = await TaskService(db).create_task(current_user, payload)
    return success_response(
        data=TaskResponse.model_validate(task).model_dump(mode="json"),
        message="Task created successfully.",
    )


@router.get("", summary="List tasks in user's teams")
async def list_tasks(
    team_id: Optional[uuid.UUID] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    assigned_to_me: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await TaskService(db).list_tasks(
        user_id=current_user.id,
        team_id=team_id,
        status=status_filter,
        assigned_to_me=assigned_to_me,
        pagination=PaginationParams(page=page, page_size=page_size),
    )
    return success_response(
        data={
            "items": [TaskResponse.model_validate(t).model_dump(mode="json") for t in res.items],
            "total": res.total,
            "page": res.page,
            "page_size": res.page_size,
            "total_pages": res.total_pages,
        },
        message="Tasks retrieved.",
    )


@router.get("/{task_id}", summary="Get task details")
async def get_task(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    task = await TaskService(db).get_task_authorized(task_id, current_user.id)
    return success_response(
        data=TaskResponse.model_validate(task).model_dump(mode="json"),
        message="Task retrieved.",
    )


@router.patch("/{task_id}", summary="Update a task")
async def update_task(
    task_id: uuid.UUID,
    payload: TaskUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    task = await TaskService(db).update_task(task_id, current_user, payload)
    return success_response(
        data=TaskResponse.model_validate(task).model_dump(mode="json"),
        message="Task updated.",
    )


@router.delete("/{task_id}", summary="Delete a task")
async def delete_task(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await TaskService(db).delete_task(task_id, current_user)
    return success_response(message="Task deleted.")


@router.post("/{task_id}/complete", summary="Mark task (or user's collaborative part) as completed and unlock dependents")
async def complete_task(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    result = await TaskService(db).complete_task(task_id, current_user)
    return success_response(
        data={
            "task": TaskResponse.model_validate(result["task"]).model_dump(mode="json"),
            "fully_completed": result["fully_completed"],
            "unlocked_tasks": [TaskResponse.model_validate(t).model_dump(mode="json") for t in result["unlocked_tasks"]],
            "next_task": (
                TaskResponse.model_validate(result["next_task"]).model_dump(mode="json")
                if result["next_task"]
                else None
            ),
        },
        message="Task completion processed.",
    )


@router.get("/{task_id}/dependencies", summary="Get task predecessors and successors")
async def get_task_dependencies(
    task_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await TaskService(db).get_task_authorized(task_id, current_user.id)
    repo = TaskRepository(db)
    preds = await repo.list_predecessors(task_id)
    succs = await repo.list_successors(task_id)
    return success_response(
        data={
            "predecessors": [TaskDependencyResponse.model_validate(d).model_dump(mode="json") for d in preds],
            "successors": [TaskDependencyResponse.model_validate(d).model_dump(mode="json") for d in succs],
        },
        message="Task dependencies retrieved.",
    )


@router.post("/{task_id}/dependencies/{predecessor_id}", status_code=status.HTTP_201_CREATED, summary="Add a prerequisite dependency")
async def add_task_dependency(
    task_id: uuid.UUID,
    predecessor_id: uuid.UUID,
    dependency_type: DependencyType = Query(default=DependencyType.FINISH_TO_START),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    await TaskService(db).get_task_authorized(task_id, current_user.id)
    dep = await DependencyService(db).add_dependency(predecessor_id, task_id, dependency_type)
    return success_response(
        data=TaskDependencyResponse.model_validate(dep).model_dump(mode="json"),
        message="Dependency added.",
    )
