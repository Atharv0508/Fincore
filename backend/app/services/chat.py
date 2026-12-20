from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.prompts import CHAT_SYSTEM_PROMPT
from app.agents.runner import run_agent
from app.agents.tools import TOOL_SPECS, ToolContext, execute_tool
from app.core import metrics
from app.core.telemetry import traced
from app.integrations.llm.base import LLMClient
from app.models import PayPalConnection, User
from app.schemas.agent import ChatMessageIn, ChatResponse, ToolCallOut


@traced("chat.agent", on_result=metrics.record_chat)
async def chat(
    session: AsyncSession,
    connection: PayPalConnection,
    user: User,
    messages: list[ChatMessageIn],
    llm: LLMClient,
) -> ChatResponse:
    ctx = ToolContext(session=session, connection=connection, user_id=user.id, proposals=[])

    async def dispatch(name: str, args: dict[str, Any]) -> dict[str, Any]:
        return await execute_tool(ctx, name, args)

    result = await run_agent(
        llm,
        system=CHAT_SYSTEM_PROMPT,
        history=[{"role": m.role, "content": m.content} for m in messages],
        tools=TOOL_SPECS,
        dispatch=dispatch,
    )
    return ChatResponse(
        reply=result.reply,
        tool_calls=[
            ToolCallOut(name=c.name, arguments=c.arguments, ok=c.ok) for c in result.tool_calls
        ],
        proposals=ctx.proposals,
        model=llm.model,
    )
