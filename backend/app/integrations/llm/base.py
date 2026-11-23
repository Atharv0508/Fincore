from typing import Protocol


class LLMError(Exception):
    pass


class LLMClient(Protocol):
    model: str

    async def complete_json(self, system: str, user: str) -> str: ...
