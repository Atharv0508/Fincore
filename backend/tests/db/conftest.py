"""Fixtures for tests that need a real PostgreSQL.

They use a separate database (default: fincore_test on localhost:5432), created automatically.
Override it with TEST_DATABASE_URL. The name must end in "_test" because every test starts
by truncating all tables.
"""

import asyncio
import os
import re
import uuid
from collections.abc import AsyncIterator, Sequence
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import asyncpg
import pytest
from sqlalchemy import select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from app.models import Base, Invoice, Match, Payment, PayPalConnection, Refund, User
from app.models.enums import ConnectionStatus, MatchStatus, MatchType, ReconStatus, RefundKind

DEFAULT_URL = "postgresql+asyncpg://fincore:fincore@localhost:5432/fincore_test"
TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL", DEFAULT_URL)
NOW = datetime(2026, 11, 21, 6, 0, tzinfo=UTC)


def _guard_database_name() -> str:
    name = make_url(TEST_DATABASE_URL).database or ""
    if not re.fullmatch(r"[A-Za-z0-9_]+_test", name):
        raise RuntimeError(
            f"Refusing to run: database name {name!r} must end in '_test'. These tests "
            "wipe every table, so they must never point at your development database."
        )
    return name


async def _prepare_database(name: str) -> None:
    url = make_url(TEST_DATABASE_URL)
    admin = create_async_engine(
        url.set(database="postgres"), isolation_level="AUTOCOMMIT", poolclass=NullPool
    )
    try:
        async with admin.connect() as conn:
            found = await conn.execute(
                text("SELECT 1 FROM pg_database WHERE datname = :name"), {"name": name}
            )
            if found.scalar() is None:
                await conn.execute(text(f'CREATE DATABASE "{name}"'))
    finally:
        await admin.dispose()

    engine = create_async_engine(url, poolclass=NullPool)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
    finally:
        await engine.dispose()


@pytest.fixture(scope="session")
def database() -> None:
    name = _guard_database_name()
    try:
        asyncio.run(_prepare_database(name))
    except (OSError, SQLAlchemyError, asyncpg.PostgresError) as exc:
        if os.environ.get("CI"):
            raise
        pytest.skip(f"PostgreSQL not reachable at {TEST_DATABASE_URL}: {exc!r}")


@pytest.fixture
async def engine(database: None) -> AsyncIterator[AsyncEngine]:
    eng = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)
    tables = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    async with eng.begin() as conn:
        await conn.execute(text(f"TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE"))
    yield eng
    await eng.dispose()


@pytest.fixture
def session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)


@pytest.fixture
async def session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with session_factory() as s:
        yield s


class Seed:
    """Creates and reads rows through short-lived sessions, so tests see only committed data."""

    def __init__(self, factory: async_sessionmaker[AsyncSession]) -> None:
        self._factory = factory

    async def _add[T](self, row: T) -> T:
        async with self._factory() as s:
            s.add(row)
            await s.commit()
        return row

    async def get[T](self, model: type[T], row_id: uuid.UUID) -> T:
        async with self._factory() as s:
            row = await s.get(model, row_id)
        assert row is not None, f"{model.__name__} {row_id} not found"
        return row

    async def rows[T](self, model: type[T], *where: Any) -> Sequence[T]:
        async with self._factory() as s:
            result = await s.execute(select(model).where(*where))
            return result.scalars().all()

    async def user(self) -> User:
        return await self._add(User(email=f"{uuid.uuid4().hex[:8]}@test.local"))

    async def connection(
        self,
        *,
        user: User | None = None,
        status: ConnectionStatus = ConnectionStatus.ACTIVE,
        last_synced_at: datetime | None = None,
    ) -> PayPalConnection:
        owner = user or await self.user()
        return await self._add(
            PayPalConnection(
                user_id=owner.id,
                label="test",
                client_id="client",
                client_secret_encrypted="x",
                status=status,
                last_synced_at=last_synced_at,
            )
        )

    async def invoice(
        self,
        connection: PayPalConnection,
        *,
        number: str = "INV-1",
        amount: str = "10.00",
        email: str | None = "buyer@test.com",
        currency: str = "USD",
        status: str = "SENT",
        recon: ReconStatus = ReconStatus.UNPAID,
    ) -> Invoice:
        return await self._add(
            Invoice(
                connection_id=connection.id,
                external_id=f"EXT-{number}",
                invoice_number=number,
                customer_name="Test Buyer",
                customer_email=email,
                amount=Decimal(amount),
                currency=currency,
                status=status,
                recon_status=recon,
                issued_at=NOW,
            )
        )

    async def payment(
        self,
        connection: PayPalConnection,
        *,
        external_id: str = "PAY-1",
        amount: str = "10.00",
        email: str | None = "buyer@test.com",
        currency: str = "USD",
        invoice: Invoice | None = None,
    ) -> Payment:
        gross = Decimal(amount)
        return await self._add(
            Payment(
                connection_id=connection.id,
                external_id=external_id,
                invoice_id=invoice.id if invoice else None,
                gross_amount=gross,
                fee_amount=Decimal("0.50"),
                net_amount=gross - Decimal("0.50"),
                currency=currency,
                status="COMPLETED",
                payer_email=email,
                paid_at=NOW + timedelta(hours=1),
            )
        )

    async def match(
        self,
        connection: PayPalConnection,
        invoice: Invoice,
        payment: Payment | None,
        *,
        status: MatchStatus = MatchStatus.SUGGESTED,
        match_type: MatchType = MatchType.FUZZY,
    ) -> Match:
        return await self._add(
            Match(
                connection_id=connection.id,
                invoice_id=invoice.id,
                payment_id=payment.id if payment else None,
                match_type=match_type,
                status=status,
                confidence=Decimal("0.800"),
                reason="test",
            )
        )

    async def refund(
        self,
        connection: PayPalConnection,
        *,
        payment: Payment | None,
        amount: str,
        external_id: str = "REF-1",
        original: str | None = None,
        fee_adjustment: str = "0",
    ) -> Refund:
        return await self._add(
            Refund(
                connection_id=connection.id,
                external_id=external_id,
                original_external_id=original,
                payment_id=payment.id if payment else None,
                kind=RefundKind.REFUND,
                amount=Decimal(amount),
                fee_adjustment=Decimal(fee_adjustment),
                currency="USD",
                status="S",
                occurred_at=NOW + timedelta(days=1),
            )
        )


@pytest.fixture
def seed(session_factory: async_sessionmaker[AsyncSession]) -> Seed:
    return Seed(session_factory)
