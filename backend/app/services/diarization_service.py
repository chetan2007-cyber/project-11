from typing import Sequence

from app.speech.diarization import NormalizedDiarizedSegment, normalize_speaker_labels
from app.speech.providers.base import RawTranscriptSegment


class DiarizationService:
    def process_segments(self, raw_segments: Sequence[RawTranscriptSegment]) -> list[NormalizedDiarizedSegment]:
        return normalize_speaker_labels(raw_segments)
