from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class RawTranscriptSegment:
    speaker_label: str
    text: str
    start_time: float
    end_time: float
    language: str
    confidence: float


@dataclass
class TranscriptionResult:
    provider: str
    detected_language: str
    segments: list[RawTranscriptSegment]
    duration_seconds: Optional[float] = None


class SpeechProvider(ABC):
    """Provider-independent interface for Speech-to-Text and speaker diarization."""

    name: str = "base"
    supports_kannada: bool = False
    supports_diarization: bool = False

    @abstractmethod
    async def transcribe_file(
        self,
        audio_path: Path,
        language_hint: Optional[str] = None,
        diarize: bool = True,
    ) -> TranscriptionResult:
        raise NotImplementedError
