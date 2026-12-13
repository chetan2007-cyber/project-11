import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.validators.structured_output import ExtractedDraftTask
from app.core.constants import DependencyType, ReviewStatus, TaskStatus, TaskType
from app.models.meeting import Meeting
from app.models.task import Task
from app.services.dependency_service import DependencyService


class TaskExtractionService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.dep_service = DependencyService(db)

    async def persist_draft_tasks(
        self,
        meeting: Meeting,
        draft_tasks: list[ExtractedDraftTask],
        created_by: uuid.UUID,
    ) -> list[Task]:
        created_tasks: list[Task] = []
        title_to_task: dict[str, Task] = {}

        for dt in draft_tasks:
            assignee_uuid = uuid.UUID(dt.assignee_id) if dt.assignee_id else None
            task = Task(
                team_id=meeting.team_id,
                meeting_id=meeting.id,
                title=dt.title,
                description=dt.description,
                created_by=created_by,
                primary_assignee_id=assignee_uuid,
                status=TaskStatus.PENDING_REVIEW.value,
                priority=dt.priority.value,
                deadline=dt.deadline,
                estimated_duration=dt.estimated_duration,
                task_type=TaskType.COLLABORATIVE.value if dt.collaborator_ids else TaskType.ACTION_ITEM.value,
                extraction_confidence=dt.confidence,
                review_status=ReviewStatus.PENDING.value,
                source_segment_ids=dt.source_segment_ids,
            )
            self.db.add(task)
            await self.db.flush()
            created_tasks.append(task)
            title_to_task[dt.title.lower().strip()] = task

        # Link draft dependencies by title if matched within the extracted batch
        for dt, task in zip(draft_tasks, created_tasks):
            for dep_title in dt.dependencies:
                pred = title_to_task.get(dep_title.lower().strip())
                if pred and pred.id != task.id:
                    try:
                        await self.dep_service.add_dependency(
                            predecessor_task_id=pred.id,
                            successor_task_id=task.id,
                            dependency_type=DependencyType.FINISH_TO_START,
                        )
                    except Exception:
                        pass

        await self.db.flush()
        return created_tasks
