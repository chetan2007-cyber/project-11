from abc import ABC, abstractmethod
from typing import Type, TypeVar
from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class AIProvider(ABC):
    name: str = "base"

    @abstractmethod
    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_cls: Type[T],
    ) -> T:
        raise NotImplementedError

    @abstractmethod
    async def generate_text(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError
