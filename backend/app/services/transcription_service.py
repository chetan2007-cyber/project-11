import uuid
from pathlib import Path
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.transcript_segment import TranscriptSegment
from app.services.diarization_service import DiarizationService
from app.services.speaker_matching_service import SpeakerMatchingService
from app.speech.providers.factory import get_speech_provider


class TranscriptionService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.diarization = DiarizationService()
        self.speaker_matching = SpeakerMatchingService(db)

    async def transcribe_and_persist(
        self,
        meeting_id: uuid.UUID,
        audio_path: Path,
        language_hint: Optional[str] = None,
    ) -> list[TranscriptSegment]:
        provider = get_speech_provider(language_hint=language_hint)
        result = await provider.transcribe_file(audio_path=audio_path, language_hint=language_hint, diarize=True)

        normalized_segments = self.diarization.process_segments(result.segments)
        unique_speakers = list(dict.fromkeys(seg.speaker_id for seg in normalized_segments))
        speaker_to_participant = await self.speaker_matching.match_speakers(meeting_id, unique_speakers)

        persisted: list[TranscriptSegment] = []
        for seg in normalized_segments:
            record = TranscriptSegment(
                meeting_id=meeting_id,
                participant_id=speaker_to_participant.get(seg.speaker_id),
                speaker_id=seg.speaker_id,
                start_time=seg.start_time,
                end_time=seg.end_time,
                original_text=seg.original_text,
                normalized_text=seg.normalized_text,
                language=seg.language,
                confidence=seg.confidence,
            )
            self.db.add(record)
            persisted.append(record)

        await self.db.flush()
        return persisted
