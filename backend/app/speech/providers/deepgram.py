from pathlib import Path
from typing import Optional

import httpx

from app.core.config import get_settings
from app.core.exceptions import ProviderUnavailableError
from app.speech.language_detection import detect_segment_language
from app.speech.providers.base import RawTranscriptSegment, SpeechProvider, TranscriptionResult


class DeepgramSpeechProvider(SpeechProvider):
    name = "deepgram"
    supports_kannada = False  # Deepgram Nova-2 supports en/multi; Whisper/AssemblyAI recommended for Kannada
    supports_diarization = True

    def __init__(self, api_key: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.DEEPGRAM_API_KEY
        self.timeout = settings.STT_TIMEOUT_SECONDS

    async def transcribe_file(
        self,
        audio_path: Path,
        language_hint: Optional[str] = None,
        diarize: bool = True,
    ) -> TranscriptionResult:
        if not self.api_key:
            raise ProviderUnavailableError("DEEPGRAM_API_KEY is not configured.", code="STT_NOT_CONFIGURED")

        params = {
            "model": "nova-2",
            "smart_format": "true",
            "punctuate": "true",
            "utterances": "true",
            "diarize": str(diarize).lower(),
        }
        if language_hint in ("en", "en-US", "en-IN"):
            params["language"] = "en"
        else:
            params["detect_language"] = "true"

        headers = {
            "Authorization": f"Token {self.api_key}",
            "Content-Type": "application/octet-stream",
        }
        audio_bytes = audio_path.read_bytes()

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(
                "https://api.deepgram.com/v1/listen",
                params=params,
                headers=headers,
                content=audio_bytes,
            )
            if resp.status_code >= 400:
                raise ProviderUnavailableError(
                    f"Deepgram API error ({resp.status_code}).",
                    code="DEEPGRAM_ERROR",
                )
            data = resp.json()

        results = data.get("results", {})
        utterances = results.get("utterances") or []
        segments: list[RawTranscriptSegment] = []

        for utt in utterances:
            text = utt.get("transcript", "").strip()
            if not text:
                continue
            lang = detect_segment_language(text, hint=language_hint)
            segments.append(
                RawTranscriptSegment(
                    speaker_label=f"spk_{utt.get('speaker', 0)}",
                    text=text,
                    start_time=float(utt.get("start", 0.0)),
                    end_time=float(utt.get("end", 0.0)),
                    language=lang,
                    confidence=float(utt.get("confidence", 0.9)),
                )
            )

        detected_lang = "en"
        channels = results.get("channels") or []
        if channels and channels[0].get("detected_language"):
            detected_lang = channels[0]["detected_language"]

        return TranscriptionResult(
            provider=self.name,
            detected_language=detected_lang,
            segments=segments,
            duration_seconds=data.get("metadata", {}).get("duration"),
        )
