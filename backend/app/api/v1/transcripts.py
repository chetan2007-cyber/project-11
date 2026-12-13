import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.schemas.transcript import TranscriptSegmentResponse
from app.services.meeting_service import MeetingService
from app.utils.response import success_response

router = APIRouter(prefix="/transcripts", tags=["Transcripts"])


@router.get("/{meeting_id}", summary="Get transcript segments by meeting ID")
async def get_meeting_transcript(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    segments = await MeetingService(db).get_transcript(meeting_id, current_user.id)
    return success_response(
        data=[TranscriptSegmentResponse.model_validate(s).model_dump(mode="json") for s in segments],
        message="Transcript retrieved.",
    )
