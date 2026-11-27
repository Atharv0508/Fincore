from decimal import Decimal

from app.models.enums import ReconStatus

PAYPAL_PAID_STATUSES = frozenset(
    {"PAID", "PARTIALLY_PAID", "REFUNDED", "PARTIALLY_REFUNDED", "MARKED_AS_REFUNDED"}
)
ZERO = Decimal("0")


def compute_recon_status(
    *,
    invoice_amount: Decimal,
    paypal_status: str,
    confirmed_total: Decimal,
    has_pending: bool,
    refunded_total: Decimal = ZERO,
) -> tuple[ReconStatus, str]:
    """confirmed_total: gross of confirmed payments. refunded_total: returned on those."""
    net = confirmed_total - refunded_total
    if net < ZERO:
        return ReconStatus.EXCEPTION, f"refunds exceed confirmed payments by {-net}"
    if refunded_total > ZERO and net == ZERO:
        return ReconStatus.REFUNDED, "fully refunded"
    if net > invoice_amount:
        return ReconStatus.EXCEPTION, f"overpaid by {net - invoice_amount}"
    if net == invoice_amount:
        return ReconStatus.PAID, "fully covered by confirmed payments"
    if net > ZERO:
        reason = f"{invoice_amount - net} still outstanding"
        if refunded_total > ZERO:
            reason += f" ({refunded_total} refunded)"
        return ReconStatus.PARTIAL, reason
    if has_pending:
        return ReconStatus.EXCEPTION, "possible payment match needs review"
    if paypal_status in PAYPAL_PAID_STATUSES:
        return ReconStatus.EXCEPTION, "PayPal reports a payment but none is matched"
    return ReconStatus.UNPAID, "no payment found"
