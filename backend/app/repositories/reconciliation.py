import uuid
from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PayPalConnection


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
