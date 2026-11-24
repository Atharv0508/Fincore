import uuid
from datetime import datetime
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import ProposalStatus, ProposalType
from app.schemas.reconciliation import PageMeta


class ChatMessageIn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=4000)


class ChatRequest(BaseModel):
    messages: list[ChatMessageIn] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def last_message_is_from_user(self) -> Self:
        if self.messages[-1].role != "user":
            raise ValueError("the last message must be from the user")
        return self


class ProposalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    action_type: ProposalType
    match_id: uuid.UUID | None
    reason: str
    status: ProposalStatus
    proposed_by: uuid.UUID | None
    decided_by: uuid.UUID | None
    decided_at: datetime | None
    result: dict[str, Any] | None
    created_at: datetime


class ProposalPage(PageMeta):
    items: list[ProposalOut]


class ToolCallOut(BaseModel):
    name: str
    arguments: dict[str, Any]
    ok: bool


class ChatResponse(BaseModel):
    reply: str
    tool_calls: list[ToolCallOut]
    proposals: list[ProposalOut]
    model: str
