from typing import Optional, Type, TypeVar

import httpx
from pydantic import BaseModel

from app.ai.providers.base import AIProvider
from app.ai.validators.structured_output import parse_and_validate_json
from app.core.config import get_settings
from app.core.exceptions import ProviderUnavailableError

T = TypeVar("T", bound=BaseModel)


class GeminiAIProvider(AIProvider):
    name = "gemini"

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.model = model or settings.GEMINI_MODEL
        self.timeout = settings.AI_TIMEOUT_SECONDS

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_cls: Type[T],
    ) -> T:
        if not self.api_key:
            raise ProviderUnavailableError("GEMINI_API_KEY is not configured.", code="AI_NOT_CONFIGURED")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.1,
                "responseMimeType": "application/json",
            },
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, params={"key": self.api_key}, json=payload)
            if resp.status_code >= 400:
                raise ProviderUnavailableError(
                    f"Gemini API returned {resp.status_code}.",
                    code="GEMINI_API_ERROR",
                )
            data = resp.json()

        text = (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
        return parse_and_validate_json(text, schema_cls)  # type: ignore[return-value]

    async def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key:
            raise ProviderUnavailableError("GEMINI_API_KEY is not configured.", code="AI_NOT_CONFIGURED")

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.3},
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post(url, params={"key": self.api_key}, json=payload)
            if resp.status_code >= 400:
                raise ProviderUnavailableError(f"Gemini API returned {resp.status_code}.", code="GEMINI_API_ERROR")
            data = resp.json()

        return (
            data.get("candidates", [{}])[0]
            .get("content", {})
            .get("parts", [{}])[0]
            .get("text", "")
        )
