from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update

from app.core.exceptions import ConflictError
from app.models import PayPalConnection
from app.models.enums import ConnectionStatus
from app.repositories import connection as connection_repo
from app.services import refresh


@pytest.fixture(autouse=True)
def _use_test_database(monkeypatch, session_factory) -> None:
    monkeypatch.setattr(refresh, "async_session", session_factory)


async def test_only_one_holder_at_a_time(seed) -> None:
    conn = await seed.connection()

    assert await refresh._acquire_lease(conn.id) is True
    assert await refresh._acquire_lease(conn.id) is False
    await refresh._release_lease(conn.id)
    assert await refresh._acquire_lease(conn.id) is True


async def test_an_expired_lease_can_be_taken_over(seed, session_factory) -> None:
    conn = await seed.connection()
    assert await refresh._acquire_lease(conn.id) is True

    async with session_factory() as s:
        await s.execute(
            update(PayPalConnection)
            .where(PayPalConnection.id == conn.id)
            .values(refresh_lease_until=datetime.now(UTC) - timedelta(minutes=1))
        )
        await s.commit()

    assert await refresh._acquire_lease(conn.id) is True


async def test_a_disconnected_connection_cannot_be_leased(seed) -> None:
    conn = await seed.connection(status=ConnectionStatus.DISCONNECTED)

    assert await refresh._acquire_lease(conn.id) is False


async def test_lease_blocks_others_and_is_released_on_exit(seed) -> None:
    conn = await seed.connection()

    async with refresh.connection_lease(conn.id):
        with pytest.raises(ConflictError):
            async with refresh.connection_lease(conn.id):
                pass
        assert (await seed.get(PayPalConnection, conn.id)).refresh_lease_until is not None

    assert (await seed.get(PayPalConnection, conn.id)).refresh_lease_until is None


async def test_lease_is_released_when_the_work_fails(seed) -> None:
    conn = await seed.connection()

    with pytest.raises(RuntimeError):
        async with refresh.connection_lease(conn.id):
            raise RuntimeError("boom")

    assert (await seed.get(PayPalConnection, conn.id)).refresh_lease_until is None


async def test_active_connections_are_listed_least_recently_synced_first(seed, session) -> None:
    user = await seed.user()
    never = await seed.connection(user=user)
    recent = await seed.connection(user=user, last_synced_at=datetime(2026, 11, 27, tzinfo=UTC))
    older = await seed.connection(user=user, last_synced_at=datetime(2026, 11, 1, tzinfo=UTC))
    await seed.connection(user=user, status=ConnectionStatus.DISCONNECTED)
    await seed.connection(user=user, status=ConnectionStatus.ERROR)

    listed = await connection_repo.list_active(session)

    assert [connection_id for connection_id, _ in listed] == [never.id, older.id, recent.id]
