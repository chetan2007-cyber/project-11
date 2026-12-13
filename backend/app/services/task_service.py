import uuid
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    AssignmentRole,
    AssignmentStatus,
    DependencyType,
    NotificationType,
    ReviewStatus,
    TaskStatus,
    TaskType,
    UserRole,
)
from app.core.exceptions import AuthorizationError, BadRequestError, ConflictError, NotFoundError
from app.core.permissions import get_team_membership, require_team_roles
from app.models.audit_log import AuditLog
from app.models.notification import Notification
from app.models.task import Task
from app.models.task_assignment import TaskAssignment
from app.models.user import User
from app.repositories.meeting_repository import MeetingRepository
from app.repositories.task_repository import TaskRepository
from app.repositories.team_repository import TeamRepository
from app.schemas.task import (
    TaskConfirmRequest,
    TaskCreateRequest,
    TaskRejectRequest,
    TaskReviewPatchRequest,
    TaskUpdateRequest,
)
from app.services.dependency_service import DependencyService
from app.utils.datetime_utils import utc_now
from app.utils.pagination import PaginatedResult, PaginationParams


class TaskService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = TaskRepository(db)
        self.team_repo = TeamRepository(db)
        self.meeting_repo = MeetingRepository(db)
        self.dep_service = DependencyService(db)

    async def create_task(self, user: User, payload: TaskCreateRequest) -> Task:
        await get_team_membership(self.db, payload.team_id, user.id)
        if payload.primary_assignee_id:
            await get_team_membership(self.db, payload.team_id, payload.primary_assignee_id)
        for cid in payload.collaborator_ids:
            await get_team_membership(self.db, payload.team_id, cid)

        task = Task(
            team_id=payload.team_id,
            meeting_id=payload.meeting_id,
            title=payload.title.strip(),
            description=payload.description,
            created_by=user.id,
            primary_assignee_id=payload.primary_assignee_id or user.id,
            status=TaskStatus.ASSIGNED.value,
            priority=payload.priority.value,
            deadline=payload.deadline,
            estimated_duration=payload.estimated_duration,
            task_type=TaskType.COLLABORATIVE.value if payload.collaborator_ids else payload.task_type.value,
            review_status=ReviewStatus.APPROVED.value,
        )
        await self.repo.create(task)

        # Create primary and collaborator assignments
        assignee_id = task.primary_assignee_id
        if assignee_id:
            self.db.add(
                TaskAssignment(
                    task_id=task.id,
                    user_id=assignee_id,
                    assignment_role=AssignmentRole.PRIMARY.value,
                    assignment_status=AssignmentStatus.ASSIGNED.value,
                )
            )
        for cid in payload.collaborator_ids:
            if cid != assignee_id:
                self.db.add(
                    TaskAssignment(
                        task_id=task.id,
                        user_id=cid,
                        assignment_role=AssignmentRole.COLLABORATOR.value,
                        assignment_status=AssignmentStatus.ASSIGNED.value,
                    )
                )

        # Link dependencies
        for pred_id in payload.predecessor_task_ids:
            await self.dep_service.add_dependency(pred_id, task.id, DependencyType.FINISH_TO_START)

        await self.db.flush()
        return task

    async def get_task_authorized(self, task_id: uuid.UUID, user_id: uuid.UUID) -> Task:
        task = await self.repo.get_by_id(task_id)
        if not task:
            raise NotFoundError("Task not found.", code="TASK_NOT_FOUND")
        await get_team_membership(self.db, task.team_id, user_id)
        return task

    async def list_tasks(
        self,
        user_id: uuid.UUID,
        team_id: Optional[uuid.UUID],
        status: Optional[str],
        assigned_to_me: bool,
        pagination: PaginationParams,
    ) -> PaginatedResult[Task]:
        if team_id:
            await get_team_membership(self.db, team_id, user_id)
        items, total = await self.repo.list_for_user_teams(
            user_id=user_id,
            team_id=team_id,
            status=status,
            assigned_to_me=assigned_to_me,
            offset=pagination.offset,
            limit=pagination.page_size,
        )
        return PaginatedResult.create(items=list(items), total=total, page=pagination.page, page_size=pagination.page_size)

    async def update_task(self, task_id: uuid.UUID, user: User, payload: TaskUpdateRequest) -> Task:
        task = await self.get_task_authorized(task_id, user.id)
        if payload.version is not None and payload.version != task.version:
            raise ConflictError(
                "Task was modified by another user. Refresh and retry.",
                code="OPTIMISTIC_LOCK_CONFLICT",
            )

        if payload.title is not None:
            task.title = payload.title.strip()
        if payload.description is not None:
            task.description = payload.description
        if payload.primary_assignee_id is not None:
            await get_team_membership(self.db, task.team_id, payload.primary_assignee_id)
            task.primary_assignee_id = payload.primary_assignee_id
        if payload.priority is not None:
            task.priority = payload.priority.value
        if payload.deadline is not None:
            task.deadline = payload.deadline
        if payload.estimated_duration is not None:
            task.estimated_duration = payload.estimated_duration
        if payload.status is not None:
            if payload.status == TaskStatus.ASSIGNED and await self.dep_service.has_incomplete_prerequisites(task.id):
                raise ConflictError("Cannot mark task ASSIGNED while prerequisites are incomplete.", code="TASK_BLOCKED")
            task.status = payload.status.value

        task.version += 1
        await self.db.flush()
        return task

    async def delete_task(self, task_id: uuid.UUID, user: User) -> None:
        task = await self.get_task_authorized(task_id, user.id)
        await require_team_roles(self.db, task.team_id, user.id, [UserRole.ADMIN_HR, UserRole.TEAM_LEAD])
        await self.db.delete(task)
        await self.db.flush()

    # --- Meeting Task Review & Confirmation ---

    async def list_review_tasks(self, meeting_id: uuid.UUID, user_id: uuid.UUID) -> list[Task]:
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")
        await get_team_membership(self.db, meeting.team_id, user_id)
        return list(await self.repo.list_meeting_review_tasks(meeting_id))

    async def patch_review_task(
        self,
        meeting_id: uuid.UUID,
        task_id: uuid.UUID,
        user: User,
        payload: TaskReviewPatchRequest,
    ) -> Task:
        task = await self.get_task_authorized(task_id, user.id)
        if task.meeting_id != meeting_id:
            raise NotFoundError("Task does not belong to this meeting.", code="TASK_NOT_FOUND")
        if task.review_status == ReviewStatus.APPROVED.value:
            raise ConflictError("Task has already been confirmed.", code="ALREADY_CONFIRMED")

        if payload.title is not None:
            task.title = payload.title.strip()
        if payload.description is not None:
            task.description = payload.description
        if payload.primary_assignee_id is not None:
            await get_team_membership(self.db, task.team_id, payload.primary_assignee_id)
            task.primary_assignee_id = payload.primary_assignee_id
        if payload.deadline is not None:
            task.deadline = payload.deadline
        if payload.priority is not None:
            task.priority = payload.priority.value
        if payload.estimated_duration is not None:
            task.estimated_duration = payload.estimated_duration

        if payload.collaborator_ids is not None:
            for cid in payload.collaborator_ids:
                await get_team_membership(self.db, task.team_id, cid)
            existing_assignments = await self.repo.list_assignments(task.id)
            for a in existing_assignments:
                if a.assignment_role == AssignmentRole.COLLABORATOR.value:
                    await self.db.delete(a)
            for cid in payload.collaborator_ids:
                if cid != task.primary_assignee_id:
                    self.db.add(
                        TaskAssignment(
                            task_id=task.id,
                            user_id=cid,
                            assignment_role=AssignmentRole.COLLABORATOR.value,
                        )
                    )
            if payload.collaborator_ids:
                task.task_type = TaskType.COLLABORATIVE.value

        if payload.predecessor_task_ids is not None:
            existing_preds = await self.repo.list_predecessors(task.id)
            for dep in existing_preds:
                await self.db.delete(dep)
            await self.db.flush()
            for pred_id in payload.predecessor_task_ids:
                await self.dep_service.add_dependency(pred_id, task.id, DependencyType.FINISH_TO_START)

        task.version += 1
        await self.db.flush()
        return task

    async def confirm_tasks(
        self,
        meeting_id: uuid.UUID,
        user: User,
        payload: TaskConfirmRequest,
    ) -> list[Task]:
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")
        await require_team_roles(self.db, meeting.team_id, user.id, [UserRole.ADMIN_HR, UserRole.TEAM_LEAD])

        confirmed: list[Task] = []
        for task_id in payload.task_ids:
            task = await self.repo.get_by_id(task_id)
            if not task or task.meeting_id != meeting_id:
                raise NotFoundError(f"Task {task_id} not found for this meeting.", code="TASK_NOT_FOUND")

            # Idempotent handling if already approved
            if task.review_status == ReviewStatus.APPROVED.value:
                confirmed.append(task)
                continue

            if task.primary_assignee_id:
                await get_team_membership(self.db, task.team_id, task.primary_assignee_id)
                existing = await self.repo.get_assignment(task.id, task.primary_assignee_id)
                if not existing:
                    self.db.add(
                        TaskAssignment(
                            task_id=task.id,
                            user_id=task.primary_assignee_id,
                            assignment_role=AssignmentRole.PRIMARY.value,
                            assignment_status=AssignmentStatus.ASSIGNED.value,
                        )
                    )

            is_blocked = await self.dep_service.has_incomplete_prerequisites(task.id)
            task.review_status = ReviewStatus.APPROVED.value
            task.status = TaskStatus.BLOCKED.value if is_blocked else TaskStatus.ASSIGNED.value
            task.version += 1

            # Notify assignee (only once on transition from PENDING -> APPROVED)
            if task.primary_assignee_id:
                self.db.add(
                    Notification(
                        user_id=task.primary_assignee_id,
                        team_id=task.team_id,
                        notification_type=NotificationType.TASK_ASSIGNED.value,
                        title=f"New task assigned: {task.title}",
                        message=(
                            f"You have been assigned '{task.title}'."
                            if not is_blocked
                            else f"Task '{task.title}' is assigned to you and waiting on prerequisite tasks."
                        ),
                        metadata_json={"task_id": str(task.id), "meeting_id": str(meeting_id)},
                    )
                )

            self.db.add(
                AuditLog(
                    user_id=user.id,
                    team_id=task.team_id,
                    action="TASK_CONFIRMED",
                    resource_type="task",
                    resource_id=str(task.id),
                )
            )
            confirmed.append(task)

        # If all meeting tasks are reviewed, mark meeting COMPLETED
        all_tasks = await self.repo.list_meeting_review_tasks(meeting_id)
        if all(t.review_status != ReviewStatus.PENDING.value for t in all_tasks):
            meeting.processing_status = "COMPLETED"

        await self.db.flush()
        return confirmed

    async def reject_tasks(self, meeting_id: uuid.UUID, user: User, payload: TaskRejectRequest) -> list[Task]:
        meeting = await self.meeting_repo.get_by_id(meeting_id)
        if not meeting:
            raise NotFoundError("Meeting not found.", code="MEETING_NOT_FOUND")
        await require_team_roles(self.db, meeting.team_id, user.id, [UserRole.ADMIN_HR, UserRole.TEAM_LEAD])

        rejected: list[Task] = []
        for task_id in payload.task_ids:
            task = await self.repo.get_by_id(task_id)
            if not task or task.meeting_id != meeting_id:
                raise NotFoundError(f"Task {task_id} not found for this meeting.", code="TASK_NOT_FOUND")
            task.review_status = ReviewStatus.REJECTED.value
            task.status = TaskStatus.CANCELLED.value
            task.version += 1
            rejected.append(task)

        await self.db.flush()
        return rejected

    # --- Task Completion & Dependency Unlocking ---

    async def complete_task(self, task_id: uuid.UUID, user: User) -> dict:
        task = await self.get_task_authorized(task_id, user.id)
        if task.status == TaskStatus.BLOCKED.value:
            raise ConflictError("Cannot complete a blocked task before its prerequisites finish.", code="TASK_BLOCKED")
        if task.status == TaskStatus.COMPLETED.value:
            return {"task": task, "unlocked_tasks": [], "next_task": await self._get_next_task(user.id)}

        assignments = list(await self.repo.list_assignments(task.id))
        user_assignment = next((a for a in assignments if a.user_id == user.id), None)

        # Authorization: user must be primary assignee, collaborator, or team lead/admin
        if task.primary_assignee_id != user.id and not user_assignment:
            await require_team_roles(self.db, task.team_id, user.id, [UserRole.ADMIN_HR, UserRole.TEAM_LEAD])

        now = utc_now()
        if user_assignment:
            user_assignment.assignment_status = AssignmentStatus.COMPLETED.value
            user_assignment.completed_at = now

        # Check if collaborative task still has incomplete assignments
        all_done = True
        if len(assignments) > 1:
            all_done = all(a.assignment_status == AssignmentStatus.COMPLETED.value for a in assignments)

        unlocked_tasks: list[Task] = []
        if all_done:
            task.status = TaskStatus.COMPLETED.value
            task.completed_at = now
            task.version += 1
            unlocked_tasks = await self.dep_service.unlock_dependents(task.id)

            for unlocked in unlocked_tasks:
                if unlocked.primary_assignee_id:
                    self.db.add(
                        Notification(
                            user_id=unlocked.primary_assignee_id,
                            team_id=unlocked.team_id,
                            notification_type=NotificationType.DEPENDENCY_UNLOCKED.value,
                            title=f"Task unlocked: {unlocked.title}",
                            message=f"Prerequisite '{task.title}' is complete. '{unlocked.title}' is now ready to start.",
                            metadata_json={"task_id": str(unlocked.id), "unlocked_by": str(task.id)},
                        )
                    )
        else:
            # Collaborative task: notify other collaborators of partial completion
            task.status = TaskStatus.IN_PROGRESS.value
            task.version += 1
            for a in assignments:
                if a.user_id != user.id and a.assignment_status != AssignmentStatus.COMPLETED.value:
                    self.db.add(
                        Notification(
                            user_id=a.user_id,
                            team_id=task.team_id,
                            notification_type=NotificationType.TASK_COMPLETED.value,
                            title=f"Collaborator completed part of: {task.title}",
                            message=f"{user.full_name} completed their part of '{task.title}'.",
                            metadata_json={"task_id": str(task.id)},
                        )
                    )

        self.db.add(
            AuditLog(
                user_id=user.id,
                team_id=task.team_id,
                action="TASK_COMPLETED" if all_done else "TASK_PARTIAL_COMPLETED",
                resource_type="task",
                resource_id=str(task.id),
            )
        )
        await self.db.flush()

        next_task = await self._get_next_task(user.id)
        return {
            "task": task,
            "unlocked_tasks": unlocked_tasks,
            "next_task": next_task,
            "fully_completed": all_done,
        }

    async def _get_next_task(self, user_id: uuid.UUID) -> Optional[Task]:
        tasks = await self.repo.list_user_actionable_tasks(user_id, include_blocked=False)
        return tasks[0] if tasks else None
