import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    BadRequestError,
    NotFoundError,
    UpstreamError,
    WebhookSignatureInvalid,
)
from app.core.security import decrypt_secret
from app.integrations.paypal.client import PayPalAPIError, PayPalClient
from app.models.enums import ConnectionStatus, EventSource
from app.repositories import connection as connection_repo
from app.repositories import raw_event as raw_event_repo


@dataclass(frozen=True)
class IngestResult:
    event_id: str
    event_type: str
    is_new: bool


async def ingest_paypal_webhook(
    session: AsyncSession,
    connection_id: uuid.UUID,
    headers: Mapping[str, str],
    event: dict[str, Any],
) -> IngestResult:
    connection = await connection_repo.get_by_id(session, connection_id)
    if connection is None or connection.status == ConnectionStatus.DISCONNECTED:
        raise NotFoundError("connection not found")
    if not connection.webhook_id:
        raise BadRequestError("webhook id not configured for this connection")

    event_id = event.get("id")
    event_type = event.get("event_type")
    if not isinstance(event_id, str) or not isinstance(event_type, str):
        raise BadRequestError("event is missing id or event_type")

    try:
        async with PayPalClient(
            connection.client_id,
            decrypt_secret(connection.client_secret_encrypted),
            connection.environment,
        ) as client:
            verified = await client.verify_webhook(headers, connection.webhook_id, event)
    except (PayPalAPIError, httpx.HTTPError) as exc:
        raise UpstreamError(str(exc)) from exc

    if not verified:
        raise WebhookSignatureInvalid()

    is_new = await raw_event_repo.insert_if_new(
        session,
        connection_id=connection.id,
        source=EventSource.WEBHOOK,
        event_type=event_type,
        external_id=event_id,
        payload=event,
        signature_verified=True,
    )
    await session.commit()
    return IngestResult(event_id=event_id, event_type=event_type, is_new=is_new)
