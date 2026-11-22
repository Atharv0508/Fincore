import uuid
from collections.abc import Sequence
from datetime import UTC, datetime
from decimal import Decimal

from app.models.enums import MatchType
from app.services.matching.scoring import MIN_SCORE, score_pair
from app.services.matching.types import InvoiceData, PaymentData, Proposal

ZERO = Decimal("0")
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
SKIP_STATUSES = frozenset({"DRAFT", "CANCELLED", "SCHEDULED"})


def propose_matches(
    invoices: Sequence[InvoiceData],
    payments: Sequence[PaymentData],
    *,
    confirmed_totals: dict[uuid.UUID, Decimal],
    taken_payment_ids: set[uuid.UUID],
    existing_pairs: set[tuple[uuid.UUID, uuid.UUID | None]],
) -> list[Proposal]:
    """Pure function: decides which new matches to create. Touches no database."""
    taken = set(taken_payment_ids)
    totals = dict(confirmed_totals)
    reconcilable = {i.id: i for i in invoices if i.paypal_status not in SKIP_STATUSES}
    proposals: list[Proposal] = []

    # Stage 1: payments PayPal already links to an invoice.
    for pay in payments:
        inv = reconcilable.get(pay.linked_invoice_id) if pay.linked_invoice_id else None
        if (
            inv is None
            or pay.id in taken
            or (inv.id, pay.id) in existing_pairs
            or inv.currency != pay.currency
        ):
            continue
        taken.add(pay.id)
        totals[inv.id] = totals.get(inv.id, ZERO) + pay.amount
        proposals.append(
            Proposal(
                invoice_id=inv.id,
                payment_id=pay.id,
                match_type=MatchType.EXACT,
                confidence=Decimal("1.000"),
                reason="payment linked to invoice by PayPal",
                auto_confirm=True,
            )
        )

    # Stage 2: score every remaining pair.
    candidates = []
    for inv in reconcilable.values():
        if totals.get(inv.id, ZERO) >= inv.amount:
            continue
        for pay in payments:
            if pay.id in taken or (inv.id, pay.id) in existing_pairs:
                continue
            score = score_pair(inv, pay)
            if score is not None and score.total >= MIN_SCORE:
                candidates.append((inv, pay, score))

    candidates.sort(
        key=lambda c: (
            -c[2].total,
            c[0].issued_at or EPOCH,
            c[1].paid_at or EPOCH,
            str(c[0].id),
            str(c[1].id),
        )
    )

    closed: set[uuid.UUID] = set()
    for inv, pay, score in candidates:
        if pay.id in taken or inv.id in closed:
            continue
        taken.add(pay.id)
        already_paid = totals.get(inv.id, ZERO)
        auto = score.amount_equal and score.email_exact and score.date_ok and already_paid == ZERO
        if auto:
            totals[inv.id] = already_paid + pay.amount
        if pay.amount >= inv.amount - already_paid:
            closed.add(inv.id)
        proposals.append(
            Proposal(
                invoice_id=inv.id,
                payment_id=pay.id,
                match_type=MatchType.EXACT if auto else MatchType.FUZZY,
                confidence=score.total,
                reason=score.reason,
                auto_confirm=auto,
            )
        )
    return proposals
