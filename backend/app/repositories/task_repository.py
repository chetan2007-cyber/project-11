import uuid
from datetime import datetime
from typing import Optional, Sequence

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ReviewStatus, TaskStatus
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.task_dependency import TaskDependency
from app.models.team_membership import TeamMembership


class TaskRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, task: Task) -> Task:
        self.db.add(task)
        await self.db.flush()
        return task

    async def get_by_id(self, task_id: uuid.UUID) -> Optional[Task]:
        res = await self.db.execute(select(Task).where(Task.id == task_id))
        return res.scalar_one_or_none()

    async def list_for_user_teams(
        self,
        user_id: uuid.UUID,
        team_id: Optional[uuid.UUID] = None,
        status: Optional[str] = None,
        assigned_to_me: bool = False,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[Sequence[Task], int]:
        base = (
            select(Task)
            .join(TeamMembership, TeamMembership.team_id == Task.team_id)
            .where(TeamMembership.user_id == user_id, TeamMembership.is_active.is_(True))
        )
        if team_id:
            base = base.where(Task.team_id == team_id)
        if status:
            base = base.where(Task.status == status)
        if assigned_to_me:
            assigned_subq = select(TaskAssignment.task_id).where(TaskAssignment.user_id == user_id)
            base = base.where(or_(Task.primary_assignee_id == user_id, Task.id.in_(assigned_subq)))

        total = (await self.db.execute(select(func.count()).select_from(base.subquery()))).scalar_one()
        items = (
            await self.db.execute(base.order_by(Task.created_at.desc()).offset(offset).limit(limit))
        ).scalars().all()
        return items, total

    async def list_meeting_review_tasks(self, meeting_id: uuid.UUID) -> Sequence[Task]:
        res = await self.db.execute(
            select(Task)
            .where(Task.meeting_id == meeting_id)
            .order_by(Task.created_at.asc())
        )
        return res.scalars().all()

    async def list_assignments(self, task_id: uuid.UUID) -> Sequence[TaskAssignment]:
        res = await self.db.execute(select(TaskAssignment).where(TaskAssignment.task_id == task_id))
        return res.scalars().all()

    async def get_assignment(self, task_id: uuid.UUID, user_id: uuid.UUID) -> Optional[TaskAssignment]:
        res = await self.db.execute(
            select(TaskAssignment).where(
                TaskAssignment.task_id == task_id,
                TaskAssignment.user_id == user_id,
            )
        )
        return res.scalar_one_or_none()

    async def list_predecessors(self, task_id: uuid.UUID) -> Sequence[TaskDependency]:
        res = await self.db.execute(
            select(TaskDependency).where(TaskDependency.successor_task_id == task_id)
        )
        return res.scalars().all()

    async def list_successors(self, task_id: uuid.UUID) -> Sequence[TaskDependency]:
        res = await self.db.execute(
            select(TaskDependency).where(TaskDependency.predecessor_task_id == task_id)
        )
        return res.scalars().all()

    async def list_user_actionable_tasks(
        self,
        user_id: uuid.UUID,
        include_blocked: bool = True,
    ) -> Sequence[Task]:
        assigned_subq = select(TaskAssignment.task_id).where(TaskAssignment.user_id == user_id)
        allowed_statuses = [TaskStatus.ASSIGNED.value, TaskStatus.IN_PROGRESS.value]
        if include_blocked:
            allowed_statuses.append(TaskStatus.BLOCKED.value)
        stmt = (
            select(Task)
            .where(
                or_(Task.primary_assignee_id == user_id, Task.id.in_(assigned_subq)),
                Task.review_status == ReviewStatus.APPROVED.value,
                Task.status.in_(allowed_statuses),
            )
            .order_by(Task.deadline.asc().nulls_last(), Task.created_at.asc())
        )
        res = await self.db.execute(stmt)
        return res.scalars().all()

    async def list_user_tasks_in_range(
        self,
        user_id: uuid.UUID,
        start_utc: datetime,
        end_utc: datetime,
    ) -> Sequence[Task]:
        assigned_subq = select(TaskAssignment.task_id).where(TaskAssignment.user_id == user_id)
        stmt = (
            select(Task)
            .where(
                or_(Task.primary_assignee_id == user_id, Task.id.in_(assigned_subq)),
                Task.review_status == ReviewStatus.APPROVED.value,
                or_(
                    Task.scheduled_start.between(start_utc, end_utc),
                    Task.deadline.between(start_utc, end_utc),
                    Task.completed_at.between(start_utc, end_utc),
                ),
            )
            .order_by(Task.scheduled_start.asc().nulls_last(), Task.deadline.asc().nulls_last())
        )
        res = await self.db.execute(stmt)
        return res.scalars().all()
