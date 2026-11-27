import uuid
from decimal import Decimal

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Payment, Refund


async def link_to_payments(session: AsyncSession, connection_id: uuid.UUID) -> int:
    """Attach refunds to their original payment once both are in the database."""
    result = await session.execute(
        update(Refund)
        .where(
            Refund.connection_id == connection_id,
            Refund.payment_id.is_(None),
            Refund.original_external_id == Payment.external_id,
            Payment.connection_id == connection_id,
        )
        .values(payment_id=Payment.id)
        .returning(Refund.id)
    )
    return len(result.all())


async def refunded_by_payment(
    session: AsyncSession, connection_id: uuid.UUID
) -> dict[uuid.UUID, Decimal]:
    rows = await session.execute(
        select(Refund.payment_id, func.sum(Refund.amount))
        .where(Refund.connection_id == connection_id, Refund.payment_id.is_not(None))
        .group_by(Refund.payment_id)
    )
    return {pid: Decimal(total) for pid, total in rows.all() if pid is not None}


async def count_unlinked(session: AsyncSession, connection_id: uuid.UUID) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(Refund)
        .where(Refund.connection_id == connection_id, Refund.payment_id.is_(None))
    )
    return int(result.scalar_one())
