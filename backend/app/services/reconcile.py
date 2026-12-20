import uuid
from dataclasses import dataclass
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from app.core import metrics
from app.core.exceptions import NotFoundError
from app.core.telemetry import traced
from app.models import AuditLog, Match, Payment
from app.models.enums import ActorType, MatchStatus
from app.repositories import connection as connection_repo
from app.repositories import reconciliation as recon_repo
from app.repositories import refund as refund_repo
from app.services.matching.engine import SKIP_STATUSES, propose_matches
from app.services.matching.status import compute_recon_status
from app.services.matching.types import InvoiceData, PaymentData

ZERO = Decimal("0")


@dataclass(frozen=True)
class ReconcileSummary:
    auto_confirmed: int
    suggested: int
    status_changes: int
    unmatched_payments: int


@traced("reconcile.connection", on_result=metrics.record_reconcile)
async def reconcile_connection(session: AsyncSession, connection_id: uuid.UUID) -> ReconcileSummary:
    if await connection_repo.get_by_id(session, connection_id) is None:
        raise NotFoundError("connection not found")

    invoices = await recon_repo.list_invoices(session, connection_id)
    payments = await recon_repo.list_payments(session, connection_id)
    matches = await recon_repo.list_matches(session, connection_id)
    refunds = await refund_repo.refunded_by_payment(session, connection_id)
    payments_by_id = {p.id: p for p in payments}

    # What humans and earlier runs already decided.
    existing_pairs = {(m.invoice_id, m.payment_id) for m in matches}
    taken = {
        m.payment_id
        for m in matches
        if m.payment_id is not None and m.status != MatchStatus.REJECTED
    }
    gross: dict[uuid.UUID, Decimal] = {}
    refunded: dict[uuid.UUID, Decimal] = {}
    pending: set[uuid.UUID] = set()

    def add_confirmed(invoice_id: uuid.UUID, payment: Payment) -> None:
        gross[invoice_id] = gross.get(invoice_id, ZERO) + payment.gross_amount
        refunded[invoice_id] = refunded.get(invoice_id, ZERO) + refunds.get(payment.id, ZERO)

    for m in matches:
        if m.status == MatchStatus.CONFIRMED:
            paid = payments_by_id.get(m.payment_id) if m.payment_id else None
            if paid is not None:
                add_confirmed(m.invoice_id, paid)
        elif m.status == MatchStatus.SUGGESTED:
            pending.add(m.invoice_id)

    net_totals = {key: total - refunded.get(key, ZERO) for key, total in gross.items()}
    proposals = propose_matches(
        [
            InvoiceData(i.id, i.amount, i.currency, i.customer_email, i.issued_at, i.status)
            for i in invoices
        ],
        [
            PaymentData(p.id, p.gross_amount, p.currency, p.payer_email, p.paid_at, p.invoice_id)
            for p in payments
        ],
        confirmed_totals=net_totals,
        taken_payment_ids=taken,
        existing_pairs=existing_pairs,
    )

    auto_confirmed = suggested = 0
    for prop in proposals:
        match = Match(
            id=uuid.uuid4(),
            connection_id=connection_id,
            invoice_id=prop.invoice_id,
            payment_id=prop.payment_id,
            match_type=prop.match_type,
            status=MatchStatus.CONFIRMED if prop.auto_confirm else MatchStatus.SUGGESTED,
            confidence=prop.confidence,
            reason=prop.reason,
        )
        session.add(match)
        taken.add(prop.payment_id)
        if prop.auto_confirm:
            payment = payments_by_id[prop.payment_id]
            payment.invoice_id = prop.invoice_id
            add_confirmed(prop.invoice_id, payment)
            auto_confirmed += 1
        else:
            pending.add(prop.invoice_id)
            suggested += 1
        session.add(
            AuditLog(
                connection_id=connection_id,
                actor_type=ActorType.SYSTEM,
                action="match.auto_confirmed" if prop.auto_confirm else "match.suggested",
                entity_type="match",
                entity_id=match.id,
                after={
                    "invoice_id": str(prop.invoice_id),
                    "payment_id": str(prop.payment_id),
                    "confidence": str(prop.confidence),
                    "reason": prop.reason,
                },
            )
        )

    status_changes = 0
    for inv in invoices:
        if inv.status in SKIP_STATUSES:
            continue
        new_status, reason = compute_recon_status(
            invoice_amount=inv.amount,
            paypal_status=inv.status,
            confirmed_total=gross.get(inv.id, ZERO),
            refunded_total=refunded.get(inv.id, ZERO),
            has_pending=inv.id in pending,
        )
        if new_status != inv.recon_status:
            session.add(
                AuditLog(
                    connection_id=connection_id,
                    actor_type=ActorType.SYSTEM,
                    action="invoice.status_changed",
                    entity_type="invoice",
                    entity_id=inv.id,
                    before={"recon_status": inv.recon_status.value},
                    after={"recon_status": new_status.value, "reason": reason},
                )
            )
            inv.recon_status = new_status
            status_changes += 1

    await session.commit()
    return ReconcileSummary(
        auto_confirmed=auto_confirmed,
        suggested=suggested,
        status_changes=status_changes,
        unmatched_payments=sum(1 for p in payments if p.id not in taken),
    )
