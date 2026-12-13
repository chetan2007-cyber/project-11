import asyncio
import logging
import uuid
from pathlib import Path

from sqlalchemy import select

from app.core.constants import ProcessingStatus
from app.core.database import AsyncSessionLocal
from app.models.audit_log import BackgroundJobRecord
from app.models.meeting import Meeting
from app.services.meeting_analysis_service import MeetingAnalysisService
from app.services.transcription_service import TranscriptionService
from app.workers.celery_app import celery_app

logger = logging.getLogger(__name__)


async def _run_meeting_pipeline_async(meeting_id_str: str, job_id_str: str | None = None) -> dict:
    meeting_id = uuid.UUID(meeting_id_str)
    async with AsyncSessionLocal() as db:
        meeting_res = await db.execute(select(Meeting).where(Meeting.id == meeting_id))
        meeting = meeting_res.scalar_one_or_none()
        if not meeting:
            return {"status": "error", "reason": "meeting_not_found"}

        job = None
        if job_id_str:
            job_res = await db.execute(select(BackgroundJobRecord).where(BackgroundJobRecord.id == uuid.UUID(job_id_str)))
            job = job_res.scalar_one_or_none()

        try:
            meeting.processing_status = ProcessingStatus.PROCESSING.value
            if job:
                job.status = "RUNNING"
                job.attempts += 1
            await db.commit()

            if meeting.recording_url and not meeting.recording_url.startswith("s3://"):
                audio_path = Path(meeting.recording_url)
                if audio_path.exists():
                    await TranscriptionService(db).transcribe_and_persist(
                        meeting_id=meeting.id,
                        audio_path=audio_path,
                        language_hint=meeting.language,
                    )

            analysis = await MeetingAnalysisService(db).analyze_meeting(meeting.id)
            if job:
                job.status = "COMPLETED"
            await db.commit()
            return {
                "status": "completed",
                "meeting_id": str(meeting.id),
                "draft_tasks_count": len(analysis.draft_tasks),
            }
        except Exception as exc:
            await db.rollback()
            async with AsyncSessionLocal() as err_db:
                m_res = await err_db.execute(select(Meeting).where(Meeting.id == meeting_id))
                m = m_res.scalar_one_or_none()
                if m:
                    m.processing_status = ProcessingStatus.FAILED.value
                if job_id_str:
                    j_res = await err_db.execute(
                        select(BackgroundJobRecord).where(BackgroundJobRecord.id == uuid.UUID(job_id_str))
                    )
                    j = j_res.scalar_one_or_none()
                    if j:
                        j.status = "FAILED"
                        j.error_message = str(exc)[:1000]
                await err_db.commit()
            raise


@celery_app.task(bind=True, max_retries=3, autoretry_for=(Exception,), retry_backoff=True)
def process_meeting_pipeline(self, meeting_id: str, job_id: str | None = None) -> dict:
    return asyncio.run(_run_meeting_pipeline_async(meeting_id, job_id))
