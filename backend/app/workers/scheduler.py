"""Periodically refreshes every active PayPal connection.

python -m app.workers.scheduler
"""

import asyncio
import logging
import math
import signal
from datetime import UTC, datetime

from app.core.config import settings
from app.core.database import async_session, engine
from app.core.logging import setup_logging
from app.core.telemetry import setup_telemetry
from app.repositories import connection as connection_repo
from app.services.refresh import refresh_connection

logger = logging.getLogger("app.workers.scheduler")

FIRST_SYNC_DAYS = 30
MIN_DAYS = 7
MAX_DAYS = 90
OVERLAP_DAYS = 2


def lookback_days(last_synced_at: datetime | None, now: datetime) -> int:
    """How far back to search: since the last sync plus overlap, within sane bounds."""
    if last_synced_at is None:
        return FIRST_SYNC_DAYS
    elapsed_days = max((now - last_synced_at).total_seconds(), 0.0) / 86400
    return min(max(math.ceil(elapsed_days) + OVERLAP_DAYS, MIN_DAYS), MAX_DAYS)


async def run_cycle(stop: asyncio.Event) -> int:
    async with async_session() as session:
        targets = await connection_repo.list_active(session)
    refreshed = 0
    for connection_id, last_synced_at in targets:
        if stop.is_set():
            break
        days = lookback_days(last_synced_at, datetime.now(UTC))
        if await refresh_connection(connection_id, days=days) is not None:
            refreshed += 1
    return refreshed


async def main() -> None:
    setup_logging()
    setup_telemetry("fincore-worker")
    stop = asyncio.Event()
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    interval = max(1, settings.sync_interval_minutes) * 60
    logger.info("scheduler started, refreshing every %d minute(s)", interval // 60)
    while not stop.is_set():
        try:
            refreshed = await run_cycle(stop)
            logger.info("cycle finished: %d connection(s) refreshed", refreshed)
        except Exception:
            logger.exception("cycle failed")
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval)
        except TimeoutError:
            pass
    await engine.dispose()
    logger.info("scheduler stopped")


if __name__ == "__main__":
    asyncio.run(main())
