import uuid
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppError, BadRequestError, ConflictError, NotFoundError
from app.models import AuditLog, ProposedAction, User
from app.models.enums import ActorType, MatchStatus, ProposalStatus, ProposalType
from app.repositories import proposal as proposal_repo
from app.repositories import reconciliation as recon_repo
from app.services import review as review_service
from app.services.reconcile import reconcile_connection
from app.services.refresh import connection_lease
from app.services.sync import sync_connection

MAX_PENDING = 20
MATCH_ACTIONS = (ProposalType.CONFIRM_MATCH, ProposalType.REJECT_MATCH)


@dataclass(frozen=True)
class CreateResult:
    proposal: ProposedAction
    created: bool


async def create_proposal(
    session: AsyncSession,
    connection_id: uuid.UUID,
    user_id: uuid.UUID,
    action_type: ProposalType,
    match_id: uuid.UUID | None,
    reason: str,
) -> CreateResult:
    if action_type in MATCH_ACTIONS:
        if match_id is None:
            raise BadRequestError("match_id is required for this action")
        row = await recon_repo.get_match_row(session, connection_id, match_id)
        if row is None:
            raise NotFoundError("match not found")
        status = row[0].status
        allowed = (
            (MatchStatus.SUGGESTED,)
            if action_type == ProposalType.CONFIRM_MATCH
            else (MatchStatus.SUGGESTED, MatchStatus.CONFIRMED)
        )
        if status not in allowed:
            raise BadRequestError(
                f"match is {status.value}; cannot {action_type.value.replace('_', ' ')}"
            )
    else:
        match_id = None

    existing = await proposal_repo.find_pending(session, connection_id, action_type, match_id)
    if existing is not None:
        return CreateResult(existing, created=False)
    if await proposal_repo.count_pending(session, connection_id) >= MAX_PENDING:
        raise BadRequestError("too many pending proposals; review the queue first")

    proposal = ProposedAction(
        id=uuid.uuid4(),
        connection_id=connection_id,
        action_type=action_type,
        match_id=match_id,
        reason=reason.strip(),
        status=ProposalStatus.PENDING,
        proposed_by=user_id,
    )
    session.add(proposal)
    session.add(
        AuditLog(
            connection_id=connection_id,
            actor_type=ActorType.AI,
            action="ai.action_proposed",
            entity_type="proposal",
            entity_id=proposal.id,
            after={
                "action_type": action_type.value,
                "match_id": str(match_id) if match_id else None,
                "reason": proposal.reason,
                "requested_by": str(user_id),
            },
        )
    )
    await session.commit()
    await session.refresh(proposal)
    return CreateResult(proposal, created=True)


async def _execute(
    session: AsyncSession,
    connection_id: uuid.UUID,
    action_type: ProposalType,
    match_id: uuid.UUID | None,
    user: User,
) -> dict[str, Any]:
    if action_type in MATCH_ACTIONS:
        if match_id is None:
            raise BadRequestError("proposal has no match")
        if action_type == ProposalType.CONFIRM_MATCH:
            match, _inv, _pay = await review_service.confirm_match(
                session, connection_id, match_id, user
            )
        else:
            match, _inv, _pay = await review_service.reject_match(
                session, connection_id, match_id, user
            )
        return {"match_id": str(match.id), "status": match.status.value}
    if action_type == ProposalType.RUN_SYNC:
        async with connection_lease(connection_id):
            sync = await sync_connection(session, connection_id, days=30)
        return asdict(sync)
    async with connection_lease(connection_id):
        reconcile = await reconcile_connection(session, connection_id)
    return asdict(reconcile)


async def approve_proposal(
    session: AsyncSession, connection_id: uuid.UUID, proposal_id: uuid.UUID, user: User
) -> ProposedAction:
    user_id = user.id
    proposal = await proposal_repo.get(session, connection_id, proposal_id, for_update=True)
    if proposal is None:
        raise NotFoundError("proposal not found")
    if proposal.status != ProposalStatus.PENDING:
        raise ConflictError(f"proposal is already {proposal.status.value}")

    action_type, match_id = proposal.action_type, proposal.match_id
    proposal.status = ProposalStatus.APPROVED
    proposal.decided_by = user_id
    proposal.decided_at = datetime.now(UTC)
    session.add(
        AuditLog(
            connection_id=connection_id,
            actor_type=ActorType.USER,
            actor_id=user_id,
            action="proposal.approved",
            entity_type="proposal",
            entity_id=proposal.id,
            after={"action_type": action_type.value},
        )
    )
    await session.commit()  # releases the row lock; a concurrent approver now sees "approved"

    try:
        result = await _execute(session, connection_id, action_type, match_id, user)
    except Exception as exc:
        message = exc.message if isinstance(exc, AppError) else "unexpected error"
        await session.rollback()
        await session.refresh(proposal)
        proposal.status = ProposalStatus.FAILED
        proposal.result = {"error": message}
        session.add(
            AuditLog(
                connection_id=connection_id,
                actor_type=ActorType.SYSTEM,
                action="proposal.failed",
                entity_type="proposal",
                entity_id=proposal.id,
                after={"error": message},
            )
        )
        await session.commit()
        raise

    proposal.result = result
    await session.commit()
    await session.refresh(proposal)
    return proposal


async def reject_proposal(
    session: AsyncSession, connection_id: uuid.UUID, proposal_id: uuid.UUID, user: User
) -> ProposedAction:
    proposal = await proposal_repo.get(session, connection_id, proposal_id, for_update=True)
    if proposal is None:
        raise NotFoundError("proposal not found")
    if proposal.status != ProposalStatus.PENDING:
        raise ConflictError(f"proposal is already {proposal.status.value}")
    proposal.status = ProposalStatus.REJECTED
    proposal.decided_by = user.id
    proposal.decided_at = datetime.now(UTC)
    session.add(
        AuditLog(
            connection_id=connection_id,
            actor_type=ActorType.USER,
            actor_id=user.id,
            action="proposal.rejected",
            entity_type="proposal",
            entity_id=proposal.id,
            after={"action_type": proposal.action_type.value},
        )
    )
    await session.commit()
    await session.refresh(proposal)
    return proposal
