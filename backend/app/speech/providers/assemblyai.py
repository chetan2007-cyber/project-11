import asyncio
from pathlib import Path
from typing import Optional

import httpx

from app.core.config import get_settings
from app.core.exceptions import ProviderUnavailableError
from app.speech.language_detection import detect_segment_language
from app.speech.providers.base import RawTranscriptSegment, SpeechProvider, TranscriptionResult


class AssemblyAISpeechProvider(SpeechProvider):
    name = "assemblyai"
    supports_kannada = True
    supports_diarization = True

    def __init__(self, api_key: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.ASSEMBLYAI_API_KEY
        self.timeout = settings.STT_TIMEOUT_SECONDS
        self.base_url = "https://api.assemblyai.com/v2"

    async def transcribe_file(
        self,
        audio_path: Path,
        language_hint: Optional[str] = None,
        diarize: bool = True,
    ) -> TranscriptionResult:
        if not self.api_key:
            raise ProviderUnavailableError("ASSEMBLYAI_API_KEY is not configured.", code="STT_NOT_CONFIGURED")

        headers = {"authorization": self.api_key}
        audio_bytes = audio_path.read_bytes()

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            upload_resp = await client.post(
                f"{self.base_url}/upload",
                headers=headers,
                content=audio_bytes,
            )
            if upload_resp.status_code >= 400:
                raise ProviderUnavailableError("AssemblyAI audio upload failed.", code="ASSEMBLYAI_UPLOAD_ERROR")
            upload_url = upload_resp.json()["upload_url"]

            payload: dict = {
                "audio_url": upload_url,
                "speaker_labels": diarize,
            }
            if language_hint in ("kn", "en"):
                payload["language_code"] = language_hint
            else:
                payload["language_detection"] = True

            create_resp = await client.post(f"{self.base_url}/transcript", headers=headers, json=payload)
            if create_resp.status_code >= 400:
                raise ProviderUnavailableError("AssemblyAI transcription creation failed.", code="ASSEMBLYAI_ERROR")
            transcript_id = create_resp.json()["id"]

            # Poll until completed or failed
            for _ in range(60):
                poll_resp = await client.get(f"{self.base_url}/transcript/{transcript_id}", headers=headers)
                data = poll_resp.json()
                status = data.get("status")
                if status == "completed":
                    break
                if status == "error":
                    raise ProviderUnavailableError(
                        f"AssemblyAI transcription failed: {data.get('error')}",
                        code="ASSEMBLYAI_FAILED",
                    )
                await asyncio.sleep(2)
            else:
                raise ProviderUnavailableError("AssemblyAI transcription timed out.", code="ASSEMBLYAI_TIMEOUT")

        utterances = data.get("utterances") or []
        segments: list[RawTranscriptSegment] = []
        for utt in utterances:
            text = utt.get("text", "").strip()
            if not text:
                continue
            segments.append(
                RawTranscriptSegment(
                    speaker_label=f"spk_{utt.get('speaker', 'A')}",
                    text=text,
                    start_time=float(utt.get("start", 0)) / 1000.0,
                    end_time=float(utt.get("end", 0)) / 1000.0,
                    language=detect_segment_language(text, hint=language_hint),
                    confidence=float(utt.get("confidence", 0.9)),
                )
            )

        return TranscriptionResult(
            provider=self.name,
            detected_language=data.get("language_code", language_hint or "en"),
            segments=segments,
            duration_seconds=data.get("audio_duration"),
        )
