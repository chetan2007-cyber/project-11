from dataclasses import dataclass
from typing import Sequence

from app.speech.providers.base import RawTranscriptSegment


@dataclass
class NormalizedDiarizedSegment:
    speaker_id: str
    start_time: float
    end_time: float
    original_text: str
    normalized_text: str
    language: str
    confidence: float


def normalize_speaker_labels(segments: Sequence[RawTranscriptSegment]) -> list[NormalizedDiarizedSegment]:
    """
    Assign stable meeting-scoped speaker identifiers (speaker_1, speaker_2, ...)
    preserving timestamps, confidence scores, and original script.
    Supports 10-15+ speakers without artificial caps.
    """
    speaker_map: dict[str, str] = {}
    normalized: list[NormalizedDiarizedSegment] = []

    for seg in sorted(segments, key=lambda s: (s.start_time, s.end_time)):
        raw_spk = (seg.speaker_label or "unknown").strip()
        if raw_spk not in speaker_map:
            speaker_map[raw_spk] = f"speaker_{len(speaker_map) + 1}"
        stable_id = speaker_map[raw_spk]

        text_clean = " ".join(seg.text.split())
        normalized.append(
            NormalizedDiarizedSegment(
                speaker_id=stable_id,
                start_time=round(float(seg.start_time), 3),
                end_time=round(float(seg.end_time), 3),
                original_text=seg.text,
                normalized_text=text_clean,
                language=seg.language,
                confidence=round(float(seg.confidence), 4),
            )
        )

    return normalized
