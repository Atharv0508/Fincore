import uuid
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PayPalConnection
from app.models.enums import ConnectionStatus


async def get_by_id(session: AsyncSession, connection_id: uuid.UUID) -> PayPalConnection | None:
    return await session.get(PayPalConnection, connection_id)


async def get_for_user(
    session: AsyncSession, connection_id: uuid.UUID, user_id: uuid.UUID
) -> PayPalConnection | None:
    result = await session.execute(
        select(PayPalConnection).where(
            PayPalConnection.id == connection_id, PayPalConnection.user_id == user_id
        )
    )
    return result.scalar_one_or_none()


async def list_for_user(session: AsyncSession, user_id: uuid.UUID) -> Sequence[PayPalConnection]:
    result = await session.execute(
        select(PayPalConnection)
        .where(PayPalConnection.user_id == user_id)
        .order_by(PayPalConnection.created_at)
    )
    return result.scalars().all()


async def list_active(
    session: AsyncSession,
) -> list[tuple[uuid.UUID, datetime | None]]:
    """Active connections as (id, last_synced_at), least recently synced first."""
    result = await session.execute(
        select(PayPalConnection.id, PayPalConnection.last_synced_at)
        .where(PayPalConnection.status == ConnectionStatus.ACTIVE)
        .order_by(PayPalConnection.last_synced_at.asc().nulls_first())
    )
    return [(row[0], row[1]) for row in result.all()]
