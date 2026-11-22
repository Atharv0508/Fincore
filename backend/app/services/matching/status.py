from decimal import Decimal

from app.models.enums import ReconStatus

PAYPAL_PAID_STATUSES = frozenset({"PAID", "PARTIALLY_PAID"})
ZERO = Decimal("0")


def compute_recon_status(
    *,
    invoice_amount: Decimal,
    paypal_status: str,
    confirmed_total: Decimal,
    has_pending: bool,
) -> tuple[ReconStatus, str]:
    if confirmed_total > invoice_amount:
        return ReconStatus.EXCEPTION, f"overpaid by {confirmed_total - invoice_amount}"
    if confirmed_total == invoice_amount:
        return ReconStatus.PAID, "fully covered by confirmed payments"
    if confirmed_total > ZERO:
        return ReconStatus.PARTIAL, f"{invoice_amount - confirmed_total} still outstanding"
    if has_pending:
        return ReconStatus.EXCEPTION, "possible payment match needs review"
    if paypal_status in PAYPAL_PAID_STATUSES:
        return ReconStatus.EXCEPTION, "PayPal reports a payment but none is matched"
    return ReconStatus.UNPAID, "no payment found"
