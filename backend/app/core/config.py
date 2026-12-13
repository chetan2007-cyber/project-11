from functools import lru_cache
from typing import List
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    APP_NAME: str = "HuddlePilot"
    APP_ENV: str = "development"
    DEBUG: bool = False
    SECRET_KEY: str = Field(default="dev-secret-key-change-in-production-min-32-chars")
    API_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://huddlepilot:huddlepilot@localhost:5432/huddlepilot"

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # JWT
    JWT_SECRET_KEY: str = Field(default="dev-jwt-secret-key-change-in-production-32chars")
    JWT_REFRESH_SECRET_KEY: str = Field(default="dev-jwt-refresh-secret-key-change-in-prod-32")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # AI Providers
    AI_PROVIDER: str = "gemini"  # gemini | openai | mock
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    AI_TIMEOUT_SECONDS: int = 60

    # Speech Providers (STT)
    STT_PROVIDER: str = "deepgram"  # deepgram | assemblyai | whisper | mock
    DEEPGRAM_API_KEY: str = ""
    ASSEMBLYAI_API_KEY: str = ""
    WHISPER_API_KEY: str = ""
    WHISPER_API_BASE: str = "https://api.openai.com/v1"
    STT_TIMEOUT_SECONDS: int = 120

    # TTS
    TTS_PROVIDER: str = "mock"  # openai | elevenlabs | google | mock
    TTS_API_KEY: str = ""

    # Object Storage
    STORAGE_PROVIDER: str = "local"  # local | s3
    STORAGE_BUCKET: str = "huddlepilot-audio"
    STORAGE_ACCESS_KEY: str = ""
    STORAGE_SECRET_KEY: str = ""
    STORAGE_ENDPOINT: str = ""
    LOCAL_STORAGE_PATH: str = "./storage/audio"
    MAX_AUDIO_UPLOAD_MB: int = 500

    # Google OAuth
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = "http://localhost:8000/api/v1/integrations/google/callback"

    # Microsoft OAuth
    MICROSOFT_CLIENT_ID: str = ""
    MICROSOFT_CLIENT_SECRET: str = ""
    MICROSOFT_TENANT_ID: str = "common"
    MICROSOFT_REDIRECT_URI: str = "http://localhost:8000/api/v1/integrations/microsoft/callback"
    MICROSOFT_WEBHOOK_CLIENT_STATE: str = "huddlepilot-ms-webhook-state"

    # Encryption (Fernet key)
    TOKEN_ENCRYPTION_KEY: str = ""

    # WebSockets
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_CONNECTION_TIMEOUT: int = 60

    # Email / SMTP
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@huddlepilot.local"

    # CORS
    ALLOWED_ORIGINS: str = "http://localhost:3001,http://localhost:3000,http://localhost:8000"

    # Rate Limiting
    RATE_LIMIT_REQUESTS: int = 120
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    @field_validator("APP_ENV")
    @classmethod
    def validate_env(cls, v: str) -> str:
        allowed = {"development", "test", "staging", "production"}
        if v.lower() not in allowed:
            raise ValueError(f"APP_ENV must be one of {allowed}")
        return v.lower()

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    @property
    def max_audio_upload_bytes(self) -> int:
        return self.MAX_AUDIO_UPLOAD_MB * 1024 * 1024

    def validate_production_config(self) -> None:
        """Fail fast if critical secrets are missing or insecure in production."""
        if self.APP_ENV == "production":
            insecure_markers = ("change-me", "dev-secret", "dev-jwt")
            for field_name in ("SECRET_KEY", "JWT_SECRET_KEY", "JWT_REFRESH_SECRET_KEY"):
                val = getattr(self, field_name)
                if not val or len(val) < 32 or any(m in val for m in insecure_markers):
                    raise RuntimeError(
                        f"Mandatory production configuration '{field_name}' is missing or insecure."
                    )
            if not self.TOKEN_ENCRYPTION_KEY:
                raise RuntimeError("TOKEN_ENCRYPTION_KEY is mandatory in production.")
            if self.AI_PROVIDER == "gemini" and not self.GEMINI_API_KEY:
                raise RuntimeError("GEMINI_API_KEY is required when AI_PROVIDER=gemini in production.")
            if self.AI_PROVIDER == "openai" and not self.OPENAI_API_KEY:
                raise RuntimeError("OPENAI_API_KEY is required when AI_PROVIDER=openai in production.")


@lru_cache()
def get_settings() -> Settings:
    return Settings()
