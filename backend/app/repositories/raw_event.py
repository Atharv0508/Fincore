import uuid
from typing import Any

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import RawEvent
from app.models.enums import EventSource


async def insert_if_new(
    session: AsyncSession,
    *,
    connection_id: uuid.UUID,
    source: EventSource,
    event_type: str,
    external_id: str,
    payload: dict[str, Any],
    signature_verified: bool,
) -> bool:
    """Insert a raw event. Returns False if it already existed (duplicate delivery)."""
    stmt = (
        pg_insert(RawEvent)
        .values(
            connection_id=connection_id,
            source=source,
            event_type=event_type,
            external_id=external_id,
            payload=payload,
            signature_verified=signature_verified,
        )
        .on_conflict_do_nothing(index_elements=["connection_id", "source", "external_id"])
        .returning(RawEvent.id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none() is not None
