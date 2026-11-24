import asyncio
from collections.abc import Awaitable, Callable
from typing import Any

import httpx

from app.integrations.llm.base import ChatTurn, LLMError, ToolCall

RETRY_STATUSES = frozenset({429, 500, 502, 503, 504})
MAX_RETRY_DELAY = 20.0


def _retry_delay(resp: httpx.Response, attempt: int) -> float:
    try:
        wait = float(resp.headers.get("retry-after", ""))
    except ValueError:
        wait = 2.0 * (2**attempt)
    return min(max(wait, 0.5), MAX_RETRY_DELAY)


class OpenAICompatClient:
    def __init__(
        self,
        *,
        base_url: str,
        api_key: str,
        model: str,
        timeout: float = 60.0,
        transport: httpx.AsyncBaseTransport | None = None,
        max_retries: int = 3,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.model = model
        self._max_retries = max_retries
        self._sleep = sleep
        self._http = httpx.AsyncClient(
            base_url=base_url,
            timeout=timeout,
            transport=transport,
            headers={"Authorization": f"Bearer {api_key}"},
        )

    async def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        body = {"model": self.model, "temperature": 0, **payload}
        attempt = 0
        while True:
            try:
                resp = await self._http.post("/chat/completions", json=body)
            except httpx.HTTPError as exc:
                raise LLMError("could not reach the LLM provider") from exc
            if resp.status_code not in RETRY_STATUSES or attempt >= self._max_retries:
                break
            await self._sleep(_retry_delay(resp, attempt))
            attempt += 1

        if resp.status_code != 200:
            raise LLMError(f"LLM provider returned {resp.status_code}")
        try:
            message = resp.json()["choices"][0]["message"]
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMError("unexpected LLM response shape") from exc
        if not isinstance(message, dict):
            raise LLMError("unexpected LLM response shape")
        return message

    async def complete_json(self, system: str, user: str) -> str:
        message = await self._post(
            {
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
            }
        )
        content = message.get("content")
        if not isinstance(content, str):
            raise LLMError("unexpected LLM response shape")
        return content

    async def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> ChatTurn:
        message = await self._post({"messages": messages, "tools": tools, "tool_choice": "auto"})
        content = message.get("content")
        if content is not None and not isinstance(content, str):
            raise LLMError("unexpected LLM response shape")
        calls: list[ToolCall] = []
        for raw in message.get("tool_calls") or []:
            try:
                calls.append(
                    ToolCall(
                        id=str(raw["id"]),
                        name=str(raw["function"]["name"]),
                        arguments=str(raw["function"].get("arguments") or "{}"),
                    )
                )
            except (KeyError, TypeError, AttributeError) as exc:
                raise LLMError("unexpected tool call shape") from exc
        raw_message: dict[str, Any] = {"role": "assistant", "content": content}
        if calls:
            raw_message["tool_calls"] = [
                {
                    "id": c.id,
                    "type": "function",
                    "function": {"name": c.name, "arguments": c.arguments},
                }
                for c in calls
            ]
        return ChatTurn(content=content, tool_calls=calls, raw_message=raw_message)

    async def aclose(self) -> None:
        await self._http.aclose()
