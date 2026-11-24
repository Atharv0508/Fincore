import uuid
from typing import Any

import pytest
from pydantic import ValidationError

from app.agents.runner import ToolError
from app.agents.tools import HANDLERS, TOOL_SPECS, ToolContext, execute_tool
from app.schemas.agent import ChatRequest


def _ctx() -> ToolContext:
    return ToolContext(
        session=None,  # type: ignore[arg-type]
        connection=None,  # type: ignore[arg-type]
        user_id=uuid.uuid4(),
        proposals=[],
    )


def test_every_tool_spec_has_a_handler() -> None:
    assert {s["function"]["name"] for s in TOOL_SPECS} == set(HANDLERS)


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("drop_database", {}),
        ("list_invoices", {"limit": 999}),
        ("list_invoices", {"recon_status": "bogus"}),
        ("list_invoices", {"unexpected": 1}),
        ("list_matches", {"invoice_id": "not-a-uuid"}),
        ("propose_action", {"action_type": "delete_everything", "reason": "x"}),
        ("propose_action", {"action_type": "run_sync"}),
    ],
)
async def test_bad_calls_are_rejected_before_touching_the_database(
    name: str, args: dict[str, Any]
) -> None:
    with pytest.raises(ToolError):
        await execute_tool(_ctx(), name, args)


def test_chat_request_rules() -> None:
    ChatRequest.model_validate({"messages": [{"role": "user", "content": "hi"}]})
    with pytest.raises(ValidationError):
        ChatRequest.model_validate({"messages": [{"role": "assistant", "content": "hi"}]})
    with pytest.raises(ValidationError):
        ChatRequest.model_validate({"messages": [{"role": "system", "content": "hi"}]})
    with pytest.raises(ValidationError):
        ChatRequest.model_validate({"messages": [{"role": "user", "content": ""}]})
