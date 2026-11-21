import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PayPalConnection


async def get_by_id(session: AsyncSession, connection_id: uuid.UUID) -> PayPalConnection | None:
    return await session.get(PayPalConnection, connection_id)
