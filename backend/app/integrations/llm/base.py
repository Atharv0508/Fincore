from dataclasses import dataclass
from typing import Any, Protocol


class LLMError(Exception):
    pass


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str  # raw JSON string exactly as the model produced it


@dataclass(frozen=True)
class ChatTurn:
    content: str | None
    tool_calls: list[ToolCall]
    raw_message: dict[str, Any]  # the assistant message, to append to the conversation


class LLMClient(Protocol):
    model: str

    async def complete_json(self, system: str, user: str) -> str: ...

    async def chat(
        self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]
    ) -> ChatTurn: ...
