import json
from typing import Any

import pytest

from app.agents.runner import ToolError, run_agent
from app.core.exceptions import UpstreamError
from app.integrations.llm.base import ChatTurn, ToolCall


class FakeLLM:
    model = "fake"

    def __init__(self, turns: list[ChatTurn]) -> None:
        self._turns = list(turns)
        self.seen: list[list[dict[str, Any]]] = []

    async def complete_json(self, system: str, user: str) -> str:
        raise NotImplementedError

    async def chat(self, messages: list[dict[str, Any]], tools: list[dict[str, Any]]) -> ChatTurn:
        self.seen.append(list(messages))
        return self._turns.pop(0)


def text(content: str | None) -> ChatTurn:
    return ChatTurn(
        content=content, tool_calls=[], raw_message={"role": "assistant", "content": content}
    )


def calls(*items: tuple[str, str, str]) -> ChatTurn:
    tool_calls = [ToolCall(id=i, name=n, arguments=a) for i, n, a in items]
    raw = {
        "role": "assistant",
        "content": None,
        "tool_calls": [
            {"id": t.id, "type": "function", "function": {"name": t.name, "arguments": t.arguments}}
            for t in tool_calls
        ],
    }
    return ChatTurn(content=None, tool_calls=tool_calls, raw_message=raw)


async def _run(llm: FakeLLM, dispatch: Any, max_steps: int = 6) -> Any:
    return await run_agent(
        llm,  # type: ignore[arg-type]
        system="sys",
        history=[{"role": "user", "content": "hi"}],
        tools=[],
        dispatch=dispatch,
        max_steps=max_steps,
    )


async def test_direct_answer() -> None:
    async def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
        raise AssertionError("no tool should be called")

    result = await _run(FakeLLM([text("hello")]), dispatch)
    assert result.reply == "hello"
    assert result.tool_calls == []


async def test_tool_call_then_answer() -> None:
    seen_args: list[dict[str, Any]] = []

    async def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
        seen_args.append(args)
        return {"total": 3}

    llm = FakeLLM([calls(("c1", "list_invoices", '{"limit": 3}')), text("You have 3 invoices.")])
    result = await _run(llm, dispatch)
    assert result.reply == "You have 3 invoices."
    assert seen_args == [{"limit": 3}]
    assert result.tool_calls[0].ok is True
    assert llm.seen[1][-1] == {
        "role": "tool",
        "tool_call_id": "c1",
        "content": json.dumps({"total": 3}),
    }


async def test_tool_error_is_shown_to_the_model_and_the_loop_continues() -> None:
    async def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
        raise ToolError("match not found")

    llm = FakeLLM([calls(("c1", "propose_action", "{}")), text("I could not find it.")])
    result = await _run(llm, dispatch)
    assert result.reply == "I could not find it."
    assert result.tool_calls[0].ok is False
    assert "match not found" in llm.seen[1][-1]["content"]


@pytest.mark.parametrize("bad_arguments", ["not json", "[1, 2]"])
async def test_invalid_arguments_never_reach_the_tool(bad_arguments: str) -> None:
    called = False

    async def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
        nonlocal called
        called = True
        return {}

    llm = FakeLLM([calls(("c1", "list_invoices", bad_arguments)), text("ok")])
    result = await _run(llm, dispatch)
    assert called is False
    assert result.tool_calls[0].ok is False


async def test_step_limit_raises() -> None:
    async def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
        return {}

    llm = FakeLLM([calls(("c1", "get_summary", "{}"))] * 3)
    with pytest.raises(UpstreamError):
        await _run(llm, dispatch, max_steps=3)


async def test_empty_reply_raises() -> None:
    async def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
        return {}

    with pytest.raises(UpstreamError):
        await _run(FakeLLM([text("   ")]), dispatch)


async def test_extra_calls_in_one_step_are_refused_but_answered() -> None:
    dispatched: list[str] = []

    async def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
        dispatched.append(name)
        return {}

    batch = tuple((f"c{i}", "get_summary", "{}") for i in range(6))
    llm = FakeLLM([calls(*batch), text("done")])
    result = await _run(llm, dispatch)
    assert len(dispatched) == 4
    assert len(result.tool_calls) == 6
    assert [m["role"] for m in llm.seen[1] if m["role"] == "tool"] == ["tool"] * 6


async def test_oversized_tool_result_is_replaced_with_an_error() -> None:
    async def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
        return {"blob": "x" * 20_000}

    llm = FakeLLM([calls(("c1", "list_invoices", "{}")), text("ok")])
    await _run(llm, dispatch)
    assert "too large" in llm.seen[1][-1]["content"]
