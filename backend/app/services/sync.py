import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import metrics
from app.core.exceptions import NotFoundError, UpstreamError
from app.core.security import decrypt_secret
from app.core.telemetry import traced
from app.integrations.paypal.client import PayPalAPIError, PayPalClient
from app.integrations.paypal.mappers import (
    linked_payment_ids,
    map_invoice,
    map_refund,
    map_transaction,
    skipped_transaction_note,
)
from app.models import Invoice, Payment, Refund
from app.models.enums import EventSource
from app.repositories import connection as connection_repo
from app.repositories import raw_event as raw_event_repo
from app.repositories import refund as refund_repo
from app.repositories.upsert import upsert_by_external_id

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SyncResult:
    invoices: int
    payments: int
    refunds: int = 0


async def _store_raw(
    session: AsyncSession,
    connection_id: uuid.UUID,
    event_type: str,
    external_id: str,
    payload: dict[str, Any],
) -> None:
    await raw_event_repo.insert_if_new(
        session,
        connection_id=connection_id,
        source=EventSource.SYNC,
        event_type=event_type,
        external_id=external_id,
        payload=payload,
        signature_verified=False,
    )


@traced("sync.connection", on_result=metrics.record_sync)
async def sync_connection(
    session: AsyncSession, connection_id: uuid.UUID, *, days: int = 30
) -> SyncResult:
    connection = await connection_repo.get_by_id(session, connection_id)
    if connection is None:
        raise NotFoundError("connection not found")

    now = datetime.now(UTC)
    invoice_count = payment_count = refund_count = 0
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
                await _store_raw(session, connection.id, "invoice", raw["id"], raw)
                invoice_count += 1

            async for detail in client.search_transactions(now - timedelta(days=days), now):
                refund = map_refund(detail)
                if refund is not None:
                    await upsert_by_external_id(session, Refund, connection.id, refund)
                    await _store_raw(
                        session, connection.id, "refund", refund["external_id"], detail
                    )
                    refund_count += 1
                    continue

                values = map_transaction(detail)
                if values is None:
                    note = skipped_transaction_note(detail)
                    if note:
                        logger.info("skipped transaction %s", note)
                    continue
                if (linked := invoice_by_payment.get(values["external_id"])) is not None:
                    values["invoice_id"] = linked
                await upsert_by_external_id(session, Payment, connection.id, values)
                await _store_raw(
                    session, connection.id, "transaction", values["external_id"], detail
                )
                payment_count += 1
    except (PayPalAPIError, httpx.HTTPError) as exc:
        await session.rollback()
        raise UpstreamError(str(exc)) from exc

    await refund_repo.link_to_payments(session, connection.id)
    connection.last_synced_at = now
    await session.commit()
    return SyncResult(invoices=invoice_count, payments=payment_count, refunds=refund_count)
