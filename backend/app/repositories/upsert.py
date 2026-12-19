import uuid
from typing import Any

from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Invoice, Payment, Refund


async def upsert_by_external_id(
    session: AsyncSession,
    model: type[Invoice] | type[Payment] | type[Refund],
    connection_id: uuid.UUID,
    values: dict[str, Any],
) -> uuid.UUID:
    """Insert or update a row keyed by (connection_id, external_id). Returns its id."""
    insert_stmt = pg_insert(model).values(connection_id=connection_id, **values)
    update_cols = [k for k in values if k != "external_id"]
    stmt = insert_stmt.on_conflict_do_update(
        index_elements=["connection_id", "external_id"],
        set_={
            **{k: insert_stmt.excluded[k] for k in update_cols},
            "updated_at": func.now(),
        },
    ).returning(model.id)
    result = await session.execute(stmt)
    row_id: uuid.UUID = result.scalar_one()
    return row_id
