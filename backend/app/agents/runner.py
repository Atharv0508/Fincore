import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from app.core.exceptions import UpstreamError
from app.integrations.llm.base import LLMClient, LLMError, ToolCall

MAX_STEPS = 6
MAX_CALLS_PER_STEP = 4
MAX_TOOL_RESULT_CHARS = 12_000

Dispatch = Callable[[str, dict[str, Any]], Awaitable[dict[str, Any]]]


class ToolError(Exception):
    """An expected failure the model should see (bad arguments, unknown id, ...)."""


@dataclass(frozen=True)
class ToolCallRecord:
    name: str
    arguments: dict[str, Any]
    ok: bool


@dataclass(frozen=True)
class AgentResult:
    reply: str
    tool_calls: list[ToolCallRecord]


def _encode(payload: dict[str, Any]) -> str:
    text = json.dumps(payload, ensure_ascii=True, default=str)
    if len(text) > MAX_TOOL_RESULT_CHARS:
        return json.dumps({"error": "result too large; narrow the query or lower the limit"})
    return text


async def _run_call(call: ToolCall, dispatch: Dispatch) -> tuple[ToolCallRecord, str]:
    try:
        parsed = json.loads(call.arguments or "{}")
    except ValueError:
        record = ToolCallRecord(call.name, {}, False)
        return record, _encode({"error": "arguments must be valid JSON"})
    if not isinstance(parsed, dict):
        record = ToolCallRecord(call.name, {}, False)
        return record, _encode({"error": "arguments must be a JSON object"})
    try:
        result = await dispatch(call.name, parsed)
    except ToolError as exc:
        return ToolCallRecord(call.name, parsed, False), _encode({"error": str(exc)})
    return ToolCallRecord(call.name, parsed, True), _encode(result)


async def run_agent(
    llm: LLMClient,
    *,
    system: str,
    history: list[dict[str, Any]],
    tools: list[dict[str, Any]],
    dispatch: Dispatch,
    max_steps: int = MAX_STEPS,
) -> AgentResult:
    messages: list[dict[str, Any]] = [{"role": "system", "content": system}, *history]
    records: list[ToolCallRecord] = []

    for _ in range(max_steps):
        try:
            turn = await llm.chat(messages, tools)
        except LLMError as exc:
            raise UpstreamError(str(exc)) from exc

        if not turn.tool_calls:
            reply = (turn.content or "").strip()
            if not reply:
                raise UpstreamError("AI returned an empty reply")
            return AgentResult(reply=reply, tool_calls=records)

        messages.append(turn.raw_message)
        for index, call in enumerate(turn.tool_calls):
            if index >= MAX_CALLS_PER_STEP:  # every tool_call id must still get an answer
                records.append(ToolCallRecord(call.name, {}, False))
                content = _encode({"error": "too many tool calls in one step"})
            else:
                record, content = await _run_call(call, dispatch)
                records.append(record)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": content})

    raise UpstreamError("AI did not finish within the step limit")
