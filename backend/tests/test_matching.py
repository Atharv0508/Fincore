import uuid
from datetime import UTC, datetime
from decimal import Decimal

from app.models.enums import MatchType, ReconStatus
from app.services.matching.engine import propose_matches
from app.services.matching.status import compute_recon_status
from app.services.matching.types import InvoiceData, PaymentData

D = Decimal
ISSUED = datetime(2026, 11, 21, tzinfo=UTC)
PAID = datetime(2026, 11, 21, 6, tzinfo=UTC)


def inv(
    amount: str = "10.00",
    email: str | None = "a@x.com",
    currency: str = "USD",
    status: str = "SENT",
    issued: datetime = ISSUED,
) -> InvoiceData:
    return InvoiceData(uuid.uuid4(), D(amount), currency, email, issued, status)


def pay(
    amount: str = "10.00",
    email: str | None = "a@x.com",
    currency: str = "USD",
    linked: uuid.UUID | None = None,
) -> PaymentData:
    return PaymentData(uuid.uuid4(), D(amount), currency, email, PAID, linked)


def run(
    invoices: list[InvoiceData],
    payments: list[PaymentData],
    existing: set[tuple[uuid.UUID, uuid.UUID | None]] | None = None,
):
    return propose_matches(
        invoices,
        payments,
        confirmed_totals={},
        taken_payment_ids=set(),
        existing_pairs=existing or set(),
    )


def test_exact_match_is_auto_confirmed() -> None:
    [p] = run([inv()], [pay()])
    assert p.auto_confirm and p.match_type == MatchType.EXACT and p.confidence == D("1.000")


def test_email_is_case_insensitive() -> None:
    [p] = run([inv(email="A@X.com")], [pay(email="a@x.COM")])
    assert p.auto_confirm


def test_different_email_is_only_suggested() -> None:
    [p] = run([inv()], [pay(email="someone@else.com")])
    assert not p.auto_confirm and p.match_type == MatchType.FUZZY


def test_partial_payment_is_suggested_not_confirmed() -> None:
    [p] = run([inv("10.00")], [pay("4.00")])
    assert not p.auto_confirm and p.confidence == D("0.800")


def test_currency_mismatch_never_matches() -> None:
    assert run([inv(currency="USD")], [pay(currency="EUR")]) == []


def test_unrelated_payment_is_ignored() -> None:
    assert run([inv("10.00")], [pay("999.00", email="zzz@q.com")]) == []


def test_one_payment_matches_only_one_invoice() -> None:
    older = inv(issued=datetime(2026, 11, 20, tzinfo=UTC))
    newer = inv()
    proposals = run([newer, older], [pay()])
    assert len(proposals) == 1 and proposals[0].invoice_id == older.id


def test_rejected_pair_is_not_proposed_again() -> None:
    i, p = inv(), pay()
    assert run([i], [p], existing={(i.id, p.id)}) == []


def test_draft_and_cancelled_invoices_are_skipped() -> None:
    assert run([inv(status="DRAFT"), inv(status="CANCELLED")], [pay()]) == []


def test_paypal_link_wins() -> None:
    i = inv(email=None)
    [p] = run([i], [pay(email=None, linked=i.id)])
    assert p.auto_confirm and p.reason == "payment linked to invoice by PayPal"


def _status(total: str, *, pending: bool = False, paypal: str = "SENT") -> ReconStatus:
    return compute_recon_status(
        invoice_amount=D("10.00"),
        paypal_status=paypal,
        confirmed_total=D(total),
        has_pending=pending,
    )[0]


def test_status_rules() -> None:
    assert _status("10.00") == ReconStatus.PAID
    assert _status("4.00") == ReconStatus.PARTIAL
    assert _status("12.00") == ReconStatus.EXCEPTION
    assert _status("0", pending=True) == ReconStatus.EXCEPTION
    assert _status("0", paypal="PAID") == ReconStatus.EXCEPTION
    assert _status("0") == ReconStatus.UNPAID
