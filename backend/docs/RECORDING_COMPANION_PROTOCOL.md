# Desktop Recording Companion Protocol (Bot-Free Architecture)

## Why a Desktop Companion is Required
A backend server cannot capture system audio or microphone input on a user's local machine, nor can it detect OS-level global hotkeys or continuous local wake words ("Hey Pilot") without a native desktop process.

## Companion Responsibilities (Not in Backend)
1. Request OS-level microphone and system/loopback audio permissions (WASAPI on Windows, CoreAudio/ScreenCaptureKit on macOS, PulseAudio/PipeWire on Linux).
2. Detect global hotkey & local wake word ("Hey Pilot") offline.
3. Capture `mic` and `system` audio as separate channels (`DUAL_MIC_SYSTEM`) when possible.
4. Stream or upload chunks to the HuddlePilot backend over authenticated HTTPS / WebSockets.

## Backend Ingestion Protocol

### 1. Create Recording Session
`POST /api/v1/recording-sessions` (requires active `GRANTED` meeting consent):
```json
{
  "meeting_id": "<uuid>",
  "source_type": "DESKTOP_COMPANION",
  "channels_mode": "DUAL_MIC_SYSTEM",
  "audio_format": "wav",
  "sample_rate": 16000
}
```

### 2. Stream Audio Chunks (WebSocket or HTTP)
- **WebSocket**: `ws://host/ws/recording-sessions/{session_id}/audio?token=<jwt>`
  - Send `{"type": "audio_chunk", "chunk_index": 0, "channel": "mic", "data_base64": "...", "checksum_sha256": "...", "duration_ms": 2000}`
  - Receive `{"event": "CHUNK_ACK", "chunk_index": 0, "channel": "mic", "size_bytes": 64000}`
  - Send `{"type": "pause"}` / `{"type": "resume"}`
- **Resumable HTTP Upload**: `POST /api/v1/recording-sessions/{session_id}/upload` (multipart form with `chunk_index`, `channel`, `checksum_sha256`, `file`). Idempotent on `(session_id, chunk_index, channel)`.
- **Check Missing Chunks on Reconnect**: `GET /api/v1/recording-sessions/{session_id}` returns `received_chunks`.

### 3. Complete Session & Trigger Transcription
`POST /api/v1/recording-sessions/{session_id}/complete` -> assembles chunks, stores audio reference, and queues `MEETING_PIPELINE`.
