from pathlib import Path
from typing import Optional

import httpx

from app.core.config import get_settings
from app.core.exceptions import ProviderUnavailableError
from app.speech.language_detection import detect_segment_language
from app.speech.providers.base import RawTranscriptSegment, SpeechProvider, TranscriptionResult


class WhisperSpeechProvider(SpeechProvider):
    """OpenAI Whisper-compatible STT provider (supports English, Kannada, and code-mixed speech)."""

    name = "whisper"
    supports_kannada = True
    supports_diarization = False  # Standard Whisper API does not output speaker labels natively

    def __init__(self, api_key: Optional[str] = None, api_base: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.WHISPER_API_KEY or settings.OPENAI_API_KEY
        self.api_base = (api_base or settings.WHISPER_API_BASE).rstrip("/")
        self.timeout = settings.STT_TIMEOUT_SECONDS

    async def transcribe_file(
        self,
        audio_path: Path,
        language_hint: Optional[str] = None,
        diarize: bool = True,
    ) -> TranscriptionResult:
        if not self.api_key:
            raise ProviderUnavailableError("WHISPER_API_KEY is not configured.", code="STT_NOT_CONFIGURED")

        headers = {"Authorization": f"Bearer {self.api_key}"}
        form_data = {
            "model": "whisper-1",
            "response_format": "verbose_json",
        }
        if language_hint in ("en", "kn"):
            form_data["language"] = language_hint

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            with open(audio_path, "rb") as f:
                files = {"file": (audio_path.name, f, "application/octet-stream")}
                resp = await client.post(
                    f"{self.api_base}/audio/transcriptions",
                    headers=headers,
                    data=form_data,
                    files=files,
                )
            if resp.status_code >= 400:
                raise ProviderUnavailableError(
                    f"Whisper API error ({resp.status_code}).",
                    code="WHISPER_ERROR",
                )
            data = resp.json()

        raw_segments = data.get("segments") or []
        segments: list[RawTranscriptSegment] = []
        if raw_segments:
            for seg in raw_segments:
                text = seg.get("text", "").strip()
                if not text:
                    continue
                segments.append(
                    RawTranscriptSegment(
                        speaker_label="spk_0",
                        text=text,
                        start_time=float(seg.get("start", 0.0)),
                        end_time=float(seg.get("end", 0.0)),
                        language=detect_segment_language(text, hint=language_hint),
                        confidence=0.9,
                    )
                )
        elif data.get("text"):
            text = data["text"].strip()
            segments.append(
                RawTranscriptSegment(
                    speaker_label="spk_0",
                    text=text,
                    start_time=0.0,
                    end_time=float(data.get("duration", 0.0) or 0.0),
                    language=detect_segment_language(text, hint=language_hint),
                    confidence=0.9,
                )
            )

        return TranscriptionResult(
            provider=self.name,
            detected_language=data.get("language", language_hint or "en"),
            segments=segments,
            duration_seconds=data.get("duration"),
        )
