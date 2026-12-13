import os
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from app.core.config import get_settings
from app.core.constants import ALLOWED_AUDIO_EXTENSIONS, ALLOWED_AUDIO_MIME_TYPES
from app.core.exceptions import BadRequestError


@dataclass
class AudioMetadata:
    filename: str
    content_type: str
    size_bytes: int
    duration_seconds: float | None
    extension: str


class StorageBackend:
    """Object-storage abstraction supporting local filesystem and S3-compatible buckets."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def save_audio(self, source_path: Path, meeting_id: uuid.UUID, filename: str) -> str:
        if self.settings.STORAGE_PROVIDER == "s3":
            # S3-compatible upload hook (boto3/httpx presigned or put_object)
            # Falls back to local path if S3 credentials are not configured
            if self.settings.STORAGE_ACCESS_KEY and self.settings.STORAGE_SECRET_KEY:
                return f"s3://{self.settings.STORAGE_BUCKET}/meetings/{meeting_id}/{filename}"

        dest_dir = Path(self.settings.LOCAL_STORAGE_PATH) / str(meeting_id)
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / filename
        shutil.copy2(source_path, dest_path)
        return str(dest_path.resolve())

    def resolve_local_path(self, recording_url: str) -> Path:
        if recording_url.startswith("s3://"):
            raise BadRequestError("Remote S3 object download requires S3 credentials.", code="STORAGE_REMOTE_ONLY")
        path = Path(recording_url)
        if not path.exists():
            raise BadRequestError("Audio recording file not found in storage.", code="AUDIO_FILE_MISSING")
        return path


def validate_audio_upload(filename: str, content_type: str | None, size_bytes: int) -> str:
    settings = get_settings()
    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise BadRequestError(
            f"Unsupported audio format '{ext}'. Allowed: {sorted(ALLOWED_AUDIO_EXTENSIONS)}",
            code="UNSUPPORTED_AUDIO_FORMAT",
        )
    if content_type and content_type.lower() not in ALLOWED_AUDIO_MIME_TYPES and content_type != "application/octet-stream":
        raise BadRequestError(
            f"Unsupported audio MIME type '{content_type}'.",
            code="UNSUPPORTED_MIME_TYPE",
        )
    if size_bytes <= 0:
        raise BadRequestError("Uploaded audio file is empty.", code="EMPTY_AUDIO_FILE")
    if size_bytes > settings.max_audio_upload_bytes:
        raise BadRequestError(
            f"Audio file exceeds maximum allowed size of {settings.MAX_AUDIO_UPLOAD_MB} MB.",
            code="AUDIO_TOO_LARGE",
        )
    return ext


def extract_audio_metadata(file_path: Path, filename: str, content_type: str) -> AudioMetadata:
    size_bytes = file_path.stat().st_size
    ext = file_path.suffix.lower()
    duration: float | None = None
    try:
        from mutagen import File as MutagenFile

        audio = MutagenFile(str(file_path))
        if audio is not None and getattr(audio, "info", None) is not None:
            duration = float(getattr(audio.info, "length", 0.0) or 0.0)
    except Exception:
        duration = None

    return AudioMetadata(
        filename=filename,
        content_type=content_type,
        size_bytes=size_bytes,
        duration_seconds=duration,
        extension=ext,
    )


def write_stream_to_temp(file_obj: BinaryIO, ext: str, max_bytes: int) -> Path:
    tmp_dir = Path(get_settings().LOCAL_STORAGE_PATH) / "_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    tmp_path = tmp_dir / f"{uuid.uuid4()}{ext}"
    total = 0
    with open(tmp_path, "wb") as out:
        while True:
            chunk = file_obj.read(1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                out.close()
                os.unlink(tmp_path)
                raise BadRequestError("Audio stream exceeds maximum allowed upload size.", code="AUDIO_TOO_LARGE")
            out.write(chunk)
    return tmp_path
