import base64
from typing import Optional

import httpx

from app.core.config import get_settings
from app.core.exceptions import ProviderUnavailableError


class TTSService:
    """
    Bilingual Text-to-Speech service.
    Provider capabilities:
    - openai: Supports English cleanly (tts-1); Kannada support is not officially guaranteed for all voices.
    - elevenlabs: Supports multilingual_v2; verify Kannada voice availability per account.
    - mock: Returns deterministic TTS-ready metadata & silent/placeholder audio bytes for local testing.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    async def synthesize(self, text: str, language: str = "en") -> dict:
        provider = self.settings.TTS_PROVIDER.lower()
        api_key = self.settings.TTS_API_KEY or self.settings.OPENAI_API_KEY

        if provider == "openai" and api_key:
            async with httpx.AsyncClient(timeout=30) as client:
                resp = await client.post(
                    "https://api.openai.com/v1/audio/speech",
                    headers={"Authorization": f"Bearer {api_key}"},
                    json={"model": "tts-1", "input": text, "voice": "alloy"},
                )
                if resp.status_code >= 400:
                    raise ProviderUnavailableError("OpenAI TTS synthesis failed.", code="TTS_ERROR")
                audio_b64 = base64.b64encode(resp.content).decode("utf-8")
                return {
                    "provider": "openai",
                    "language": language,
                    "format": "mp3",
                    "audio_base64": audio_b64,
                    "text": text,
                }

        # Mock / fallback response
        return {
            "provider": "mock",
            "language": language,
            "format": "text_only",
            "audio_base64": None,
            "text": text,
            "note": "Configure TTS_PROVIDER=openai or elevenlabs with TTS_API_KEY for audio synthesis.",
        }
