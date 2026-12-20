from datetime import UTC, datetime, timedelta

from sqlalchemy import delete
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import metrics
from app.core.exceptions import RateLimitError
from app.models import UsageCounter, User

# (window in seconds, max requests in that window)
LIMITS: dict[str, dict[str, list[tuple[int, int]]]] = {
    "chat": {
        "user": [(3600, 30), (86400, 150)],
        "demo": [(3600, 20), (86400, 60)],
    },
    "email": {
        "user": [(3600, 5), (86400, 15)],
        "demo": [(3600, 1), (86400, 1)],
    },
    "export": {
        "user": [(3600, 5), (86400, 15)],
        "demo": [(3600, 1), (86400, 1)],
    },
}


async def enforce(session: AsyncSession, user: User, kind: str) -> None:
    """Count one request and raise RateLimitError when a window's cap is exceeded."""
    tier = "demo" if user.is_demo else "user"
    ts = int(datetime.now(UTC).timestamp())

    # Old windows are useless; keep the table small.
    await session.execute(
        delete(UsageCounter).where(
            UsageCounter.user_id == user.id,
            UsageCounter.window_start < datetime.now(UTC) - timedelta(days=2),
        )
    )

    exceeded: int | None = None
    for seconds, limit in LIMITS[kind][tier]:
        start = datetime.fromtimestamp(ts - ts % seconds, UTC)
        stmt = (
            insert(UsageCounter)
            .values(user_id=user.id, kind=f"{kind}:{seconds}", window_start=start, count=1)
            .on_conflict_do_update(
                index_elements=["user_id", "kind", "window_start"],
                set_={"count": UsageCounter.count + 1},
            )
            .returning(UsageCounter.count)
        )
        count = (await session.execute(stmt)).scalar_one()
        if count > limit and exceeded is None:
            exceeded = seconds - ts % seconds  # seconds until this window resets

    await session.commit()  # keep the count even when we reject the request
    if exceeded is not None:
        minutes = max(1, round(exceeded / 60))
        metrics.RATE_LIMITED.add(1, {"kind": kind, "tier": tier})
        raise RateLimitError(
            f"You've reached the assistant limit. Try again in about {minutes} minute(s)."
        )
