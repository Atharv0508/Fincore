from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from app.models.enums import RefundKind

# PayPal transaction event codes for money returned to a buyer. Verify against your own data
# and extend if PayPal uses another code.
REFUND_EVENT_CODES: dict[str, RefundKind] = {
    "T1107": RefundKind.REFUND,
    "T1201": RefundKind.CHARGEBACK,
    "T1106": RefundKind.REVERSAL,
}


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    dt = datetime.fromisoformat(value)
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _money(node: dict[str, Any] | None) -> Decimal:
    if not node or node.get("value") is None:
        return Decimal("0")
    return Decimal(str(node["value"]))


def map_invoice(raw: dict[str, Any]) -> dict[str, Any]:
    detail = raw.get("detail") or {}
    recipient = ((raw.get("primary_recipients") or [{}])[0]).get("billing_info") or {}
    name = recipient.get("name") or {}
    full_name = " ".join(
        p for p in (name.get("given_name"), name.get("surname")) if p
    ) or recipient.get("business_name")
    amount = raw.get("amount") or {}
    return {
        "external_id": raw["id"],
        "invoice_number": detail.get("invoice_number"),
        "customer_name": full_name,
        "customer_email": recipient.get("email_address"),
        "amount": _money(amount),
        "currency": amount.get("currency_code") or detail.get("currency_code") or "USD",
        "status": raw.get("status", "UNKNOWN"),
        "issued_at": parse_dt(detail.get("invoice_date")),
        "due_at": parse_dt((detail.get("payment_term") or {}).get("due_date")),
    }


def linked_payment_ids(raw: dict[str, Any]) -> list[str]:
    transactions = (raw.get("payments") or {}).get("transactions") or []
    return [t["payment_id"] for t in transactions if t.get("payment_id")]


def map_transaction(detail: dict[str, Any]) -> dict[str, Any] | None:
    """Money received only. Refunds are handled by map_refund; other money-out is ignored."""
    info = detail.get("transaction_info") or {}
    amount_node = info.get("transaction_amount") or {}
    gross = _money(amount_node)
    if (
        "transaction_id" not in info
        or gross <= 0
        or info.get("transaction_event_code") in REFUND_EVENT_CODES
    ):
        return None
    fee = abs(_money(info.get("fee_amount")))
    payer = detail.get("payer_info") or {}
    return {
        "external_id": info["transaction_id"],
        "gross_amount": gross,
        "fee_amount": fee,
        "net_amount": gross - fee,
        "currency": amount_node.get("currency_code", "USD"),
        "status": info.get("transaction_status", "UNKNOWN"),
        "payer_email": payer.get("email_address"),
        "paid_at": parse_dt(info.get("transaction_initiation_date")),
    }


def map_refund(detail: dict[str, Any]) -> dict[str, Any] | None:
    info = detail.get("transaction_info") or {}
    kind = REFUND_EVENT_CODES.get(str(info.get("transaction_event_code") or ""))
    if kind is None or "transaction_id" not in info:
        return None
    amount_node = info.get("transaction_amount") or {}
    amount = abs(_money(amount_node))
    if amount == 0:
        return None
    is_txn_ref = info.get("paypal_reference_id_type") == "TXN"
    return {
        "external_id": info["transaction_id"],
        "original_external_id": info.get("paypal_reference_id") if is_txn_ref else None,
        "kind": kind,
        "amount": amount,
        "fee_adjustment": _money(info.get("fee_amount")),
        "currency": amount_node.get("currency_code", "USD"),
        "status": info.get("transaction_status", "UNKNOWN"),
        "occurred_at": parse_dt(info.get("transaction_initiation_date")),
    }


def skipped_transaction_note(detail: dict[str, Any]) -> str | None:
    """Describes a skipped refund-like transaction, so unknown event codes show up in logs."""
    info = detail.get("transaction_info") or {}
    amount = _money(info.get("transaction_amount"))
    if amount >= 0 or not info.get("paypal_reference_id"):
        return None
    return f"{info.get('transaction_id')} code={info.get('transaction_event_code')} amount={amount}"
