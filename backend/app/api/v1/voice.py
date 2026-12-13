import os
import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.user import User
from app.schemas.voice import (
    TTSRequest,
    VoiceCommandRequest,
    VoiceExecuteRequest,
    VoiceSessionResponse,
)
from app.services.tts_service import TTSService
from app.services.voice_command_service import VoiceCommandService
from app.speech.audio_normalization import validate_audio_upload, write_stream_to_temp
from app.speech.providers.factory import get_speech_provider
from app.utils.response import success_response

router = APIRouter(prefix="/voice", tags=["Hey Pilot Voice Assistant"])


@router.post("/command", summary="Process a bilingual Hey Pilot voice/text command")
async def voice_command(
    payload: VoiceCommandRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await VoiceCommandService(db).process_text_command(
        user=current_user,
        text=payload.text,
        language_hint=payload.language.value if payload.language else None,
        session_id=payload.session_id,
        confirmed=payload.confirmed,
    )
    return success_response(data=res, message="Voice command processed.")


@router.post("/execute", summary="Execute a classified voice intent directly")
async def voice_execute(
    payload: VoiceExecuteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    res = await VoiceCommandService(db).execute_intent_direct(
        user=current_user,
        intent_name=payload.intent,
        entities=payload.entities,
        language=payload.language.value,
        confirmed=payload.confirmed,
    )
    return success_response(data=res, message="Voice intent executed.")


@router.post("/speech-to-text", summary="Convert voice command audio to text")
@router.post("/transcribe", summary="Convert voice command audio to text (alias)")
async def speech_to_text(
    file: UploadFile = File(...),
    language_hint: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
) -> dict:
    settings = get_settings()
    ext = validate_audio_upload(file.filename or "voice.wav", file.content_type, file.size or 1)
    tmp_path = write_stream_to_temp(file.file, ext, settings.max_audio_upload_bytes)
    try:
        provider = get_speech_provider(language_hint=language_hint or current_user.preferred_language)
        result = await provider.transcribe_file(tmp_path, language_hint=language_hint, diarize=False)
        transcript = " ".join(s.text for s in result.segments)
        return success_response(
            data={
                "provider": result.provider,
                "detected_language": result.detected_language,
                "transcript": transcript,
                "segments": [
                    {
                        "text": s.text,
                        "language": s.language,
                        "start_time": s.start_time,
                        "end_time": s.end_time,
                        "confidence": s.confidence,
                    }
                    for s in result.segments
                ],
            },
            message="Speech-to-text completed.",
        )
    finally:
        if tmp_path.exists():
            os.unlink(tmp_path)


@router.post("/text-to-speech", summary="Convert response text to bilingual speech")
@router.post("/synthesize", summary="Convert response text to bilingual speech (alias)")
async def text_to_speech(
    payload: TTSRequest,
    current_user: User = Depends(get_current_user),
) -> dict:
    tts = await TTSService().synthesize(payload.text, language=payload.language.value)
    return success_response(data=tts, message="Text-to-speech generated.")


@router.get("/history", summary="Get user's voice command session history")
async def voice_history(
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict:
    sessions = await VoiceCommandService(db).get_history(current_user.id, limit=limit)
    return success_response(
        data=[VoiceSessionResponse.model_validate(s).model_dump(mode="json") for s in sessions],
        message="Voice history retrieved.",
    )
