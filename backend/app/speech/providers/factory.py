from pathlib import Path
from typing import Optional

from app.core.config import get_settings
from app.speech.language_detection import detect_segment_language
from app.speech.providers.assemblyai import AssemblyAISpeechProvider
from app.speech.providers.base import RawTranscriptSegment, SpeechProvider, TranscriptionResult
from app.speech.providers.deepgram import DeepgramSpeechProvider
from app.speech.providers.whisper import WhisperSpeechProvider


class MockSpeechProvider(SpeechProvider):
    """Clearly labelled mock STT provider for local development & automated testing without external API keys."""

    name = "mock"
    supports_kannada = True
    supports_diarization = True

    async def transcribe_file(
        self,
        audio_path: Path,
        language_hint: Optional[str] = None,
        diarize: bool = True,
    ) -> TranscriptionResult:
        raw = [
            RawTranscriptSegment(
                speaker_label="spk_0",
                text="We should finish the API development module by Friday.",
                start_time=1.0,
                end_time=4.8,
                language="en",
                confidence=0.96,
            ),
            RawTranscriptSegment(
                speaker_label="spk_1",
                text="ನಾವು API testing ನಾಳೆ complete ಮಾಡಬೇಕು, after API development is done.",
                start_time=5.0,
                end_time=9.4,
                language="kn-en",
                confidence=0.92,
            ),
            RawTranscriptSegment(
                speaker_label="spk_2",
                text="Once testing is completed, I will handle the production deployment.",
                start_time=9.8,
                end_time=13.5,
                language="en",
                confidence=0.94,
            ),
        ]
        for s in raw:
            s.language = detect_segment_language(s.text, hint=language_hint)
        return TranscriptionResult(
            provider=self.name,
            detected_language=language_hint or "kn-en",
            segments=raw,
            duration_seconds=14.0,
        )


def get_speech_provider(language_hint: Optional[str] = None) -> SpeechProvider:
    """
    Select speech provider based on configuration and actual language support.
    For Kannada or code-mixed Kannada-English, prefers AssemblyAI or Whisper over Deepgram.
    """
    settings = get_settings()
    provider_name = settings.STT_PROVIDER.lower()

    if provider_name == "mock":
        return MockSpeechProvider()

    # If Kannada or kn-en is requested and Deepgram is configured, select a Kannada-capable provider if available
    if language_hint in ("kn", "kn-en") and provider_name == "deepgram":
        if settings.ASSEMBLYAI_API_KEY:
            return AssemblyAISpeechProvider()
        if settings.WHISPER_API_KEY or settings.OPENAI_API_KEY:
            return WhisperSpeechProvider()

    if provider_name == "deepgram":
        return DeepgramSpeechProvider()
    if provider_name == "assemblyai":
        return AssemblyAISpeechProvider()
    if provider_name == "whisper":
        return WhisperSpeechProvider()

    return MockSpeechProvider()
