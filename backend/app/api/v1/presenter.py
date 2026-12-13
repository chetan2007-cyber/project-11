import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.presenter_service import PresenterService
from app.utils.response import success_response

router = APIRouter(prefix="/meetings", tags=["Presenter Assistant"])


@router.get("/{meeting_id}/presenter-brief", summary="Generate presenter brief for an authorized presenter")
async def get_presenter_brief(
    meeting_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    brief = await PresenterService(db).generate_presenter_brief(meeting_id, current_user)
    return success_response(data=brief, message="Presenter brief generated.")
