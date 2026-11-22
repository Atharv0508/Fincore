import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Invoice, Match, Payment


async def list_invoices(session: AsyncSession, connection_id: uuid.UUID) -> Sequence[Invoice]:
    result = await session.execute(
        select(Invoice)
        .where(Invoice.connection_id == connection_id)
        .order_by(Invoice.issued_at, Invoice.created_at)
    )
    return result.scalars().all()


async def list_payments(session: AsyncSession, connection_id: uuid.UUID) -> Sequence[Payment]:
    result = await session.execute(
        select(Payment)
        .where(Payment.connection_id == connection_id)
        .order_by(Payment.paid_at, Payment.created_at)
    )
    return result.scalars().all()


async def list_matches(session: AsyncSession, connection_id: uuid.UUID) -> Sequence[Match]:
    result = await session.execute(select(Match).where(Match.connection_id == connection_id))
    return result.scalars().all()
