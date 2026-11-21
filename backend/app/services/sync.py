import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError, UpstreamError
from app.core.security import decrypt_secret
from app.integrations.paypal.client import PayPalAPIError, PayPalClient
from app.integrations.paypal.mappers import linked_payment_ids, map_invoice, map_transaction
from app.models import Invoice, Payment
from app.models.enums import EventSource
from app.repositories import connection as connection_repo
from app.repositories import raw_event as raw_event_repo
from app.repositories.upsert import upsert_by_external_id


@dataclass(frozen=True)
class SyncResult:
    invoices: int
    payments: int


async def sync_connection(
    session: AsyncSession, connection_id: uuid.UUID, *, days: int = 30
) -> SyncResult:
    connection = await connection_repo.get_by_id(session, connection_id)
    if connection is None:
        raise NotFoundError("connection not found")

    now = datetime.now(UTC)
    invoice_count = payment_count = 0
    invoice_by_payment: dict[str, uuid.UUID] = {}

    try:
        async with PayPalClient(
            connection.client_id,
            decrypt_secret(connection.client_secret_encrypted),
            connection.environment,
        ) as client:
            async for raw in client.list_invoices():
                invoice_id = await upsert_by_external_id(
                    session, Invoice, connection.id, map_invoice(raw)
                )
                for payment_id in linked_payment_ids(raw):
                    invoice_by_payment[payment_id] = invoice_id
                await raw_event_repo.insert_if_new(
                    session,
                    connection_id=connection.id,
                    source=EventSource.SYNC,
                    event_type="invoice",
                    external_id=raw["id"],
                    payload=raw,
                    signature_verified=False,
                )
                invoice_count += 1

            async for detail in client.search_transactions(now - timedelta(days=days), now):
                values = map_transaction(detail)
                if values is None:
                    continue
                if (linked := invoice_by_payment.get(values["external_id"])) is not None:
                    values["invoice_id"] = linked
                await upsert_by_external_id(session, Payment, connection.id, values)
                await raw_event_repo.insert_if_new(
                    session,
                    connection_id=connection.id,
                    source=EventSource.SYNC,
                    event_type="transaction",
                    external_id=values["external_id"],
                    payload=detail,
                    signature_verified=False,
                )
                payment_count += 1
    except (PayPalAPIError, httpx.HTTPError) as exc:
        await session.rollback()
        raise UpstreamError(str(exc)) from exc

    connection.last_synced_at = now
    await session.commit()
    return SyncResult(invoices=invoice_count, payments=payment_count)
