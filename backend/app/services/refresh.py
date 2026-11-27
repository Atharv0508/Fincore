import asyncio
import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import func, or_, update

from app.core.database import async_session
from app.core.exceptions import AppError, ConflictError
from app.models import PayPalConnection
from app.models.enums import ConnectionStatus
from app.services.reconcile import ReconcileSummary, reconcile_connection
from app.services.sync import SyncResult, sync_connection

logger = logging.getLogger(__name__)

LEASE_DURATION = timedelta(minutes=10)
WEBHOOK_DELAY_SECONDS = 5  # lets a burst of related events land so we sync once
REFRESH_EVENT_PREFIXES = ("INVOICING.", "PAYMENT.")


@dataclass(frozen=True)
class RefreshResult:
    sync: SyncResult
    reconcile: ReconcileSummary


def should_refresh(event_type: str) -> bool:
    return event_type.startswith(REFRESH_EVENT_PREFIXES)


async def _acquire_lease(connection_id: uuid.UUID) -> bool:
    """Only one refresh per connection at a time, across processes. Expires on its own."""
    async with async_session() as session:
        result = await session.execute(
            update(PayPalConnection)
            .where(
                PayPalConnection.id == connection_id,
                PayPalConnection.status != ConnectionStatus.DISCONNECTED,
                or_(
                    PayPalConnection.refresh_lease_until.is_(None),
                    PayPalConnection.refresh_lease_until < func.now(),
                ),
            )
            .values(refresh_lease_until=func.now() + LEASE_DURATION)
            .returning(PayPalConnection.id)
        )
        acquired = result.scalar_one_or_none() is not None
        await session.commit()
    return acquired


async def _release_lease(connection_id: uuid.UUID) -> None:
    async with async_session() as session:
        await session.execute(
            update(PayPalConnection)
            .where(PayPalConnection.id == connection_id)
            .values(refresh_lease_until=None)
        )
        await session.commit()


@asynccontextmanager
async def connection_lease(connection_id: uuid.UUID) -> AsyncIterator[None]:
    """Hold the connection's refresh lease; raises ConflictError if someone else has it."""
    if not await _acquire_lease(connection_id):
        raise ConflictError("a sync is already running for this connection")
    try:
        yield
    finally:
        await _release_lease(connection_id)


async def refresh_connection(connection_id: uuid.UUID, *, days: int = 7) -> RefreshResult | None:
    """Sync from PayPal, then reconcile. Returns None if skipped or failed (never raises)."""
    try:
        async with connection_lease(connection_id):
            async with async_session() as session:
                sync = await sync_connection(session, connection_id, days=days)
                reconcile = await reconcile_connection(session, connection_id)
    except ConflictError:
        logger.info("refresh skipped for %s (already running, or disconnected)", connection_id)
        return None
    except AppError as exc:
        logger.warning("refresh failed for %s: %s", connection_id, exc.message)
        return None
    except Exception:
        logger.exception("refresh crashed for %s", connection_id)
        return None

    logger.info(
        "refreshed %s: %d invoices, %d payments synced; %d auto-confirmed, %d suggested",
        connection_id,
        sync.invoices,
        sync.payments,
        reconcile.auto_confirmed,
        reconcile.suggested,
    )
    return RefreshResult(sync=sync, reconcile=reconcile)


async def refresh_after_webhook(connection_id: uuid.UUID) -> None:
    await asyncio.sleep(WEBHOOK_DELAY_SECONDS)
    await refresh_connection(connection_id, days=7)
