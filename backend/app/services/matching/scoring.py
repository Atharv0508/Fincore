from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from rapidfuzz import fuzz

from app.services.matching.types import InvoiceData, PaymentData

MIN_SCORE = Decimal("0.6")
W_AMOUNT = Decimal("0.5")
W_EMAIL = Decimal("0.3")
W_DATE = Decimal("0.2")
EMAIL_SIMILARITY_CUTOFF = 0.85


@dataclass(frozen=True)
class Score:
    total: Decimal
    amount_equal: bool
    email_exact: bool
    date_ok: bool
    reason: str


def _norm(email: str | None) -> str | None:
    return email.strip().lower() if email and email.strip() else None


def amount_score(invoice_amount: Decimal, payment_amount: Decimal) -> Decimal:
    if payment_amount == invoice_amount:
        return Decimal("1")
    if payment_amount < invoice_amount:
        return Decimal("0.6")  # possible partial payment
    return Decimal("0.4")  # possible overpayment


def email_score(a: str | None, b: str | None) -> tuple[Decimal, bool]:
    na, nb = _norm(a), _norm(b)
    if na is None or nb is None:
        return Decimal("0"), False
    if na == nb:
        return Decimal("1"), True
    ratio = fuzz.ratio(na, nb) / 100
    if ratio >= EMAIL_SIMILARITY_CUTOFF:
        return Decimal(str(round(ratio, 3))), False
    return Decimal("0"), False


def date_score(issued_at: datetime | None, paid_at: datetime | None) -> Decimal:
    if issued_at is None or paid_at is None:
        return Decimal("0.5")
    days = (paid_at - issued_at).total_seconds() / 86400
    # -1.5 days tolerates PayPal's date-only invoice dates vs. timezones
    if -1.5 <= days <= 60:
        return Decimal("1")
    if 60 < days <= 180:
        return Decimal("0.5")
    return Decimal("0")


def score_pair(invoice: InvoiceData, payment: PaymentData) -> Score | None:
    if invoice.currency != payment.currency:
        return None
    a = amount_score(invoice.amount, payment.amount)
    e, email_exact = email_score(invoice.customer_email, payment.payer_email)
    d = date_score(invoice.issued_at, payment.paid_at)
    total = (W_AMOUNT * a + W_EMAIL * e + W_DATE * d).quantize(Decimal("0.001"))

    amount_equal = payment.amount == invoice.amount
    if amount_equal:
        amount_txt = "amount equal"
    elif payment.amount < invoice.amount:
        amount_txt = "partial amount"
    else:
        amount_txt = "amount exceeds invoice"
    email_txt = (
        "email exact"
        if email_exact
        else ("email similar" if e > 0 else "email missing or different")
    )
    date_txt = (
        "date in window"
        if d == 1
        else ("date unknown or loose" if d == Decimal("0.5") else "date outside window")
    )

    return Score(
        total=total,
        amount_equal=amount_equal,
        email_exact=email_exact,
        date_ok=d == 1,
        reason=f"{amount_txt}; {email_txt}; {date_txt}",
    )
