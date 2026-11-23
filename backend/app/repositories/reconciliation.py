import uuid
from collections.abc import Collection, Sequence
from decimal import Decimal
from typing import Literal

from sqlalchemy import ColumnElement, exists, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog, Invoice, Match, Payment
from app.models.enums import MatchStatus, ReconStatus

ZERO = Decimal("0")
PaymentMatchState = Literal["confirmed", "suggested", "unmatched"]


# --- used by the reconcile service -------------------------------------------------


async def list_invoices(session: AsyncSession, connection_id: uuid.UUID) -> Sequence[Invoice]:
    result = await session.execute(
        select(Invoice)
        .where(Invoice.connection_id == connection_id)
        .order_by(Invoice.issued_at, Invoice.created_at)
    )
    return result.scalars().all()


async def list_payments(session: AsyncSession, connection_id: uuid.UUID) -> Sequence[Payment]:
    result = await session.execute(
        select(Payment)
        .where(Payment.connection_id == connection_id)
        .order_by(Payment.paid_at, Payment.created_at)
    )
    return result.scalars().all()


async def list_matches(session: AsyncSession, connection_id: uuid.UUID) -> Sequence[Match]:
    result = await session.execute(select(Match).where(Match.connection_id == connection_id))
    return result.scalars().all()


# --- helpers -----------------------------------------------------------------------


def _paid_subquery(connection_id: uuid.UUID):  # type: ignore[no-untyped-def]
    """Per invoice: total of payments in CONFIRMED matches."""
    return (
        select(Match.invoice_id.label("invoice_id"), func.sum(Payment.gross_amount).label("paid"))
        .join(Payment, Payment.id == Match.payment_id)
        .where(Match.connection_id == connection_id, Match.status == MatchStatus.CONFIRMED)
        .group_by(Match.invoice_id)
        .subquery()
    )


def _payment_state_clause(state: PaymentMatchState) -> ColumnElement[bool]:
    def has_match(*conditions: ColumnElement[bool]) -> ColumnElement[bool]:
        return exists().where(Match.payment_id == Payment.id, *conditions)

    if state == "confirmed":
        return has_match(Match.status == MatchStatus.CONFIRMED)
    if state == "suggested":
        return has_match(Match.status == MatchStatus.SUGGESTED)
    return ~has_match(Match.status != MatchStatus.REJECTED)  # unmatched


# --- paginated reads ---------------------------------------------------------------


async def list_invoices_page(
    session: AsyncSession,
    connection_id: uuid.UUID,
    *,
    recon_status: ReconStatus | None,
    search: str | None,
    limit: int,
    offset: int,
) -> tuple[list[tuple[Invoice, Decimal]], int]:
    paid = _paid_subquery(connection_id)
    filters: list[ColumnElement[bool]] = [Invoice.connection_id == connection_id]
    if recon_status is not None:
        filters.append(Invoice.recon_status == recon_status)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Invoice.invoice_number.ilike(pattern),
                Invoice.customer_name.ilike(pattern),
                Invoice.customer_email.ilike(pattern),
            )
        )
    total = (
        await session.execute(select(func.count()).select_from(Invoice).where(*filters))
    ).scalar_one()
    rows = await session.execute(
        select(Invoice, func.coalesce(paid.c.paid, ZERO))
        .outerjoin(paid, paid.c.invoice_id == Invoice.id)
        .where(*filters)
        .order_by(Invoice.issued_at.desc().nulls_last(), Invoice.created_at.desc(), Invoice.id)
        .limit(limit)
        .offset(offset)
    )
    return [(inv, Decimal(amount)) for inv, amount in rows.all()], total


async def list_payments_page(
    session: AsyncSession,
    connection_id: uuid.UUID,
    *,
    match_state: PaymentMatchState | None,
    limit: int,
    offset: int,
) -> tuple[list[Payment], int]:
    filters: list[ColumnElement[bool]] = [Payment.connection_id == connection_id]
    if match_state is not None:
        filters.append(_payment_state_clause(match_state))
    total = (
        await session.execute(select(func.count()).select_from(Payment).where(*filters))
    ).scalar_one()
    rows = await session.execute(
        select(Payment)
        .where(*filters)
        .order_by(Payment.paid_at.desc().nulls_last(), Payment.created_at.desc(), Payment.id)
        .limit(limit)
        .offset(offset)
    )
    return list(rows.scalars().all()), total


async def list_matches_page(
    session: AsyncSession,
    connection_id: uuid.UUID,
    *,
    status: MatchStatus | None,
    invoice_id: uuid.UUID | None,
    limit: int,
    offset: int,
) -> tuple[list[tuple[Match, Invoice, Payment | None]], int]:
    filters: list[ColumnElement[bool]] = [Match.connection_id == connection_id]
    if status is not None:
        filters.append(Match.status == status)
    if invoice_id is not None:
        filters.append(Match.invoice_id == invoice_id)
    total = (
        await session.execute(select(func.count()).select_from(Match).where(*filters))
    ).scalar_one()
    rows = await session.execute(
        select(Match, Invoice, Payment)
        .join(Invoice, Invoice.id == Match.invoice_id)
        .outerjoin(Payment, Payment.id == Match.payment_id)
        .where(*filters)
        .order_by(Match.confidence.desc(), Match.created_at.desc(), Match.id)
        .limit(limit)
        .offset(offset)
    )
    return [(m, i, p) for m, i, p in rows.all()], total


async def list_audit_page(
    session: AsyncSession,
    connection_id: uuid.UUID,
    *,
    entity_type: str | None,
    entity_id: uuid.UUID | None,
    limit: int,
    offset: int,
) -> tuple[list[AuditLog], int]:
    filters: list[ColumnElement[bool]] = [AuditLog.connection_id == connection_id]
    if entity_type:
        filters.append(AuditLog.entity_type == entity_type)
    if entity_id is not None:
        filters.append(AuditLog.entity_id == entity_id)
    total = (
        await session.execute(select(func.count()).select_from(AuditLog).where(*filters))
    ).scalar_one()
    rows = await session.execute(
        select(AuditLog)
        .where(*filters)
        .order_by(AuditLog.created_at.desc(), AuditLog.id)
        .limit(limit)
        .offset(offset)
    )
    return list(rows.scalars().all()), total


# --- single-row lookups used by confirm / reject ------------------------------------


async def get_match_row(
    session: AsyncSession, connection_id: uuid.UUID, match_id: uuid.UUID
) -> tuple[Match, Invoice, Payment | None] | None:
    result = await session.execute(
        select(Match, Invoice, Payment)
        .join(Invoice, Invoice.id == Match.invoice_id)
        .outerjoin(Payment, Payment.id == Match.payment_id)
        .where(Match.id == match_id, Match.connection_id == connection_id)
    )
    row = result.one_or_none()
    if row is None:
        return None
    match, invoice, payment = row
    return match, invoice, payment


async def confirmed_total(session: AsyncSession, invoice_id: uuid.UUID) -> Decimal:
    result = await session.execute(
        select(func.coalesce(func.sum(Payment.gross_amount), ZERO))
        .join(Match, Match.payment_id == Payment.id)
        .where(Match.invoice_id == invoice_id, Match.status == MatchStatus.CONFIRMED)
    )
    return Decimal(result.scalar_one())


async def has_suggested(session: AsyncSession, invoice_id: uuid.UUID) -> bool:
    result = await session.execute(
        select(
            exists().where(Match.invoice_id == invoice_id, Match.status == MatchStatus.SUGGESTED)
        )
    )
    return bool(result.scalar_one())


# --- dashboard aggregates ----------------------------------------------------------


async def invoice_counts(
    session: AsyncSession, connection_id: uuid.UUID, exclude_statuses: Collection[str]
) -> dict[ReconStatus, int]:
    rows = await session.execute(
        select(Invoice.recon_status, func.count())
        .where(
            Invoice.connection_id == connection_id,
            Invoice.status.not_in(list(exclude_statuses)),
        )
        .group_by(Invoice.recon_status)
    )
    return {status: count for status, count in rows.all()}


async def invoiced_and_outstanding(
    session: AsyncSession, connection_id: uuid.UUID, exclude_statuses: Collection[str]
) -> dict[str, tuple[Decimal, Decimal]]:
    paid = _paid_subquery(connection_id)
    outstanding = func.greatest(Invoice.amount - func.coalesce(paid.c.paid, ZERO), ZERO)
    rows = await session.execute(
        select(Invoice.currency, func.sum(Invoice.amount), func.sum(outstanding))
        .outerjoin(paid, paid.c.invoice_id == Invoice.id)
        .where(
            Invoice.connection_id == connection_id,
            Invoice.status.not_in(list(exclude_statuses)),
        )
        .group_by(Invoice.currency)
    )
    return {cur: (Decimal(inv or 0), Decimal(out or 0)) for cur, inv, out in rows.all()}


async def collected_by_currency(
    session: AsyncSession, connection_id: uuid.UUID
) -> dict[str, tuple[Decimal, Decimal, Decimal]]:
    rows = await session.execute(
        select(
            Payment.currency,
            func.sum(Payment.gross_amount),
            func.sum(Payment.fee_amount),
            func.sum(Payment.net_amount),
        )
        .join(Match, Match.payment_id == Payment.id)
        .where(Match.connection_id == connection_id, Match.status == MatchStatus.CONFIRMED)
        .group_by(Payment.currency)
    )
    return {
        cur: (Decimal(gross or 0), Decimal(fees or 0), Decimal(net or 0))
        for cur, gross, fees, net in rows.all()
    }


async def count_matches(
    session: AsyncSession, connection_id: uuid.UUID, status: MatchStatus
) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(Match)
        .where(Match.connection_id == connection_id, Match.status == status)
    )
    return int(result.scalar_one())


async def count_payments(
    session: AsyncSession, connection_id: uuid.UUID, state: PaymentMatchState
) -> int:
    result = await session.execute(
        select(func.count())
        .select_from(Payment)
        .where(Payment.connection_id == connection_id, _payment_state_clause(state))
    )
    return int(result.scalar_one())


async def get_invoice(
    session: AsyncSession, connection_id: uuid.UUID, invoice_id: uuid.UUID
) -> Invoice | None:
    result = await session.execute(
        select(Invoice).where(Invoice.id == invoice_id, Invoice.connection_id == connection_id)
    )
    return result.scalar_one_or_none()
