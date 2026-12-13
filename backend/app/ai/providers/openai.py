from typing import Optional, Type, TypeVar

import httpx
from pydantic import BaseModel

from app.ai.providers.base import AIProvider
from app.ai.validators.structured_output import parse_and_validate_json
from app.core.config import get_settings
from app.core.exceptions import ProviderUnavailableError

T = TypeVar("T", bound=BaseModel)


class OpenAIProvider(AIProvider):
    name = "openai"

    def __init__(self, api_key: Optional[str] = None, model: Optional[str] = None) -> None:
        settings = get_settings()
        self.api_key = api_key or settings.OPENAI_API_KEY
        self.model = model or settings.OPENAI_MODEL
        self.timeout = settings.AI_TIMEOUT_SECONDS

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_cls: Type[T],
    ) -> T:
        if not self.api_key:
            raise ProviderUnavailableError("OPENAI_API_KEY is not configured.", code="AI_NOT_CONFIGURED")

        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
            if resp.status_code >= 400:
                raise ProviderUnavailableError(f"OpenAI API returned {resp.status_code}.", code="OPENAI_API_ERROR")
            data = resp.json()

        text = data["choices"][0]["message"]["content"]
        return parse_and_validate_json(text, schema_cls)  # type: ignore[return-value]

    async def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        if not self.api_key:
            raise ProviderUnavailableError("OPENAI_API_KEY is not configured.", code="AI_NOT_CONFIGURED")

        headers = {"Authorization": f"Bearer {self.api_key}"}
        payload = {
            "model": self.model,
            "temperature": 0.3,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            resp = await client.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload)
            if resp.status_code >= 400:
                raise ProviderUnavailableError(f"OpenAI API returned {resp.status_code}.", code="OPENAI_API_ERROR")
            data = resp.json()

        return data["choices"][0]["message"]["content"]
