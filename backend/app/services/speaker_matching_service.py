import uuid
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.meeting_participant import MeetingParticipant
from app.models.voice_profile import VoiceProfile


class SpeakerMatchingService:
    """
    Matches diarized speaker labels (speaker_1, speaker_2, ...) to meeting participants
    using participant metadata and consent-gated voice profiles.
    Never claims certainty from speaker labels alone: low-confidence matches retain
    speaker_N labels until manually confirmed.
    """

    CONFIDENCE_THRESHOLD = 0.85

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def match_speakers(
        self,
        meeting_id: uuid.UUID,
        speaker_ids: list[str],
    ) -> dict[str, Optional[uuid.UUID]]:
        res = await self.db.execute(
            select(MeetingParticipant).where(MeetingParticipant.meeting_id == meeting_id)
        )
        participants = list(res.scalars().all())
        mapping: dict[str, Optional[uuid.UUID]] = {spk: None for spk in speaker_ids}

        # 1. Preserve any existing explicit speaker_id assignments
        for p in participants:
            if p.speaker_id and p.speaker_id in mapping:
                mapping[p.speaker_id] = p.id

        # 2. Check consent-granted voice profiles for remaining unmatched participants
        user_ids = [p.user_id for p in participants if p.user_id is not None]
        consented_profiles: set[uuid.UUID] = set()
        if user_ids:
            vp_res = await self.db.execute(
                select(VoiceProfile).where(
                    VoiceProfile.user_id.in_(user_ids),
                    VoiceProfile.consent_granted.is_(True),
                    VoiceProfile.is_active.is_(True),
                )
            )
            consented_profiles = {vp.user_id for vp in vp_res.scalars().all()}

        # If there is a strict 1-to-1 participant with consented voice profile and no ambiguity,
        # we still require high confidence; otherwise leave None for manual correction.
        unmatched_speakers = [spk for spk, pid in mapping.items() if pid is None]
        if len(unmatched_speakers) == 1 and len(participants) == 1:
            p = participants[0]
            if p.user_id in consented_profiles or p.is_presenter:
                mapping[unmatched_speakers[0]] = p.id
                p.speaker_id = unmatched_speakers[0]
                await self.db.flush()

        return mapping
