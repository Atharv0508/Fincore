import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import ActiveConnection, CurrentUser, OwnedConnection, SessionDep
from app.integrations.llm import LLMClient, get_llm_client
from app.models import ProposedAction
from app.models.enums import ProposalStatus
from app.repositories import proposal as proposal_repo
from app.schemas.agent import ChatRequest, ChatResponse, ProposalOut, ProposalPage
from app.services import chat as chat_service
from app.services import proposals as proposal_service
from app.services import rate_limit

router = APIRouter(prefix="/connections/{connection_id}", tags=["agent"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    body: ChatRequest,
    connection: OwnedConnection,
    user: CurrentUser,
    session: SessionDep,
    llm: Annotated[LLMClient, Depends(get_llm_client)],
) -> ChatResponse:
    await rate_limit.enforce(session, user, "chat")
    return await chat_service.chat(session, connection, user, body.messages, llm)


@router.get("/proposals", response_model=ProposalPage)
async def list_proposals(
    connection: OwnedConnection,
    session: SessionDep,
    status: ProposalStatus | None = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ProposalPage:
    rows, total = await proposal_repo.list_page(
        session, connection.id, status=status, limit=limit, offset=offset
    )
    return ProposalPage(
        items=[ProposalOut.model_validate(p) for p in rows],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/proposals/{proposal_id}/approve", response_model=ProposalOut)
async def approve_proposal(
    proposal_id: uuid.UUID,
    connection: ActiveConnection,
    user: CurrentUser,
    session: SessionDep,
) -> ProposedAction:
    return await proposal_service.approve_proposal(session, connection.id, proposal_id, user)


@router.post("/proposals/{proposal_id}/reject", response_model=ProposalOut)
async def reject_proposal(
    proposal_id: uuid.UUID,
    connection: OwnedConnection,
    user: CurrentUser,
    session: SessionDep,
) -> ProposedAction:
    return await proposal_service.reject_proposal(session, connection.id, proposal_id, user)
