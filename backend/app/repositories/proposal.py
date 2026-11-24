import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import ProposedAction
from app.models.enums import ProposalStatus, ProposalType


async def get(
    session: AsyncSession,
    connection_id: uuid.UUID,
    proposal_id: uuid.UUID,
    *,
    for_update: bool = False,
) -> ProposedAction | None:
    stmt = select(ProposedAction).where(
        ProposedAction.id == proposal_id, ProposedAction.connection_id == connection_id
    )
    if for_update:
        stmt = stmt.with_for_update()
    return (await session.execute(stmt)).scalar_one_or_none()


async def find_pending(
    session: AsyncSession,
    connection_id: uuid.UUID,
    action_type: ProposalType,
    match_id: uuid.UUID | None,
) -> ProposedAction | None:
    match_clause = (
        ProposedAction.match_id == match_id
        if match_id is not None
        else ProposedAction.match_id.is_(None)
    )
    stmt = (
        select(ProposedAction)
        .where(
            ProposedAction.connection_id == connection_id,
            ProposedAction.status == ProposalStatus.PENDING,
            ProposedAction.action_type == action_type,
            match_clause,
        )
        .limit(1)
    )
    return (await session.execute(stmt)).scalars().first()


async def count_pending(session: AsyncSession, connection_id: uuid.UUID) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(ProposedAction)
        .where(
            ProposedAction.connection_id == connection_id,
            ProposedAction.status == ProposalStatus.PENDING,
        )
    )
    return int(result.scalar_one())


async def list_page(
    session: AsyncSession,
    connection_id: uuid.UUID,
    *,
    status: ProposalStatus | None,
    limit: int,
    offset: int,
) -> tuple[list[ProposedAction], int]:
    filters = [ProposedAction.connection_id == connection_id]
    if status is not None:
        filters.append(ProposedAction.status == status)
    total = (
        await session.execute(select(func.count()).select_from(ProposedAction).where(*filters))
    ).scalar_one()
    rows = await session.execute(
        select(ProposedAction)
        .where(*filters)
        .order_by(ProposedAction.created_at.desc(), ProposedAction.id)
        .limit(limit)
        .offset(offset)
    )
    return list(rows.scalars().all()), int(total)
