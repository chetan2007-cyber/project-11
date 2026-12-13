import uuid
from collections import deque

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import DependencyType, TaskStatus
from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models.task import Task
from app.models.task_dependency import TaskDependency
from app.repositories.task_repository import TaskRepository


class DependencyService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.task_repo = TaskRepository(db)

    async def add_dependency(
        self,
        predecessor_task_id: uuid.UUID,
        successor_task_id: uuid.UUID,
        dependency_type: DependencyType = DependencyType.FINISH_TO_START,
    ) -> TaskDependency:
        if predecessor_task_id == successor_task_id:
            raise BadRequestError("A task cannot depend on itself.", code="SELF_DEPENDENCY")

        pred = await self.task_repo.get_by_id(predecessor_task_id)
        succ = await self.task_repo.get_by_id(successor_task_id)
        if not pred or not succ:
            raise NotFoundError("Predecessor or successor task not found.", code="TASK_NOT_FOUND")
        if pred.team_id != succ.team_id:
            raise BadRequestError("Dependencies must belong to the same team.", code="CROSS_TEAM_DEPENDENCY")

        # Check existing
        existing = await self.db.execute(
            select(TaskDependency).where(
                TaskDependency.predecessor_task_id == predecessor_task_id,
                TaskDependency.successor_task_id == successor_task_id,
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictError("Dependency relationship already exists.", code="DUPLICATE_DEPENDENCY")

        # DAG cycle detection: verify predecessor_task_id is NOT reachable from successor_task_id
        if await self._is_reachable(start_id=successor_task_id, target_id=predecessor_task_id):
            raise ConflictError(
                "Adding this dependency would create a circular dependency cycle.",
                code="CIRCULAR_DEPENDENCY",
            )

        dep = TaskDependency(
            predecessor_task_id=predecessor_task_id,
            successor_task_id=successor_task_id,
            dependency_type=dependency_type.value,
        )
        self.db.add(dep)

        if (
            dependency_type == DependencyType.FINISH_TO_START
            and pred.status != TaskStatus.COMPLETED.value
            and succ.status == TaskStatus.ASSIGNED.value
        ):
            succ.status = TaskStatus.BLOCKED.value

        await self.db.flush()
        return dep

    async def _is_reachable(self, start_id: uuid.UUID, target_id: uuid.UUID) -> bool:
        visited: set[uuid.UUID] = set()
        queue: deque[uuid.UUID] = deque([start_id])

        while queue:
            current = queue.popleft()
            if current == target_id:
                return True
            if current in visited:
                continue
            visited.add(current)

            deps = await self.task_repo.list_successors(current)
            for d in deps:
                if d.successor_task_id not in visited:
                    queue.append(d.successor_task_id)
        return False

    async def has_incomplete_prerequisites(self, task_id: uuid.UUID) -> bool:
        preds = await self.task_repo.list_predecessors(task_id)
        for dep in preds:
            if dep.dependency_type != DependencyType.FINISH_TO_START.value:
                continue
            pred_task = await self.task_repo.get_by_id(dep.predecessor_task_id)
            if pred_task and pred_task.status != TaskStatus.COMPLETED.value:
                return True
        return False

    async def unlock_dependents(self, completed_task_id: uuid.UUID) -> list[Task]:
        """Check all downstream tasks of completed_task_id and unlock those whose prerequisites are all COMPLETED."""
        unlocked: list[Task] = []
        succ_deps = await self.task_repo.list_successors(completed_task_id)

        for dep in succ_deps:
            if dep.dependency_type != DependencyType.FINISH_TO_START.value:
                continue
            succ_task = await self.task_repo.get_by_id(dep.successor_task_id)
            if not succ_task or succ_task.status != TaskStatus.BLOCKED.value:
                continue
            if not await self.has_incomplete_prerequisites(succ_task.id):
                succ_task.status = TaskStatus.ASSIGNED.value
                succ_task.version += 1
                unlocked.append(succ_task)

        if unlocked:
            await self.db.flush()
        return unlocked
