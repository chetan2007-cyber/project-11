# Integration Guide

## 1. Speech-to-Text (STT) Providers

| Provider | Diarization | English (`en`) | Kannada (`kn`) | Code-Mixed (`kn-en`) |
|---|---|---|---|---|
| **AssemblyAI** | Yes (`speaker_labels`) | Yes | Yes | Supported |
| **OpenAI Whisper** | No (single speaker unless paired) | Yes | Yes | Yes |
| **Deepgram Nova-2** | Yes (`diarize=true`) | Yes | Limited | Multilingual (`multi`) |

When `language_hint` is `kn` or `kn-en`, `get_speech_provider()` automatically prefers AssemblyAI or Whisper if configured.

## 2. Online Meeting Audio & Transcripts (Google Meet & Microsoft Teams)

- **Important**: Standard Google Calendar OAuth (`calendar.events`) and standard Microsoft Graph `Calendars.ReadWrite` do **NOT** provide live meeting audio streams.
- **Google Meet**: Post-meeting transcripts and recordings require Google Meet REST API v2 (`meetings.space.readonly`) and Workspace recording/transcription enabled by the organization admin.
- **Microsoft Teams**: Post-meeting transcripts require `OnlineMeetings.Read` and `OnlineMeetingTranscript.Read.All` with tenant admin consent. Live real-time audio capture requires a registered Teams Calling/Media Bot via the Graph Communications API.

## 3. Text-to-Speech (TTS)

- `TTS_PROVIDER=openai`: Uses OpenAI `tts-1` for English audio synthesis.
- `TTS_PROVIDER=mock`: Returns structured TTS-ready text responses for local testing.
- For Kannada voice synthesis, configure a provider with verified Kannada voices (e.g., Google Cloud TTS `kn-IN` or ElevenLabs multilingual v2).
