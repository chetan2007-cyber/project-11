import os
import uuid
from pathlib import Path
from typing import BinaryIO

from app.core.config import get_settings
from app.speech.audio_normalization import (
    AudioMetadata,
    StorageBackend,
    extract_audio_metadata,
    validate_audio_upload,
    write_stream_to_temp,
)


class AudioService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.storage = StorageBackend()

    def ingest_upload(
        self,
        meeting_id: uuid.UUID,
        file_obj: BinaryIO,
        filename: str,
        content_type: str | None,
        declared_size: int | None = None,
    ) -> tuple[str, AudioMetadata]:
        ext = validate_audio_upload(filename, content_type, declared_size or 1)
        tmp_path = write_stream_to_temp(file_obj, ext, self.settings.max_audio_upload_bytes)
        try:
            actual_size = tmp_path.stat().st_size
            validate_audio_upload(filename, content_type, actual_size)
            meta = extract_audio_metadata(tmp_path, filename, content_type or "application/octet-stream")
            safe_name = f"{uuid.uuid4()}{ext}"
            storage_url = self.storage.save_audio(tmp_path, meeting_id, safe_name)
            return storage_url, meta
        finally:
            if tmp_path.exists():
                os.unlink(tmp_path)

    def resolve_audio_path(self, recording_url: str) -> Path:
        return self.storage.resolve_local_path(recording_url)
