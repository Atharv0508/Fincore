from decimal import Decimal
from typing import Any

from app.integrations.paypal.mappers import map_refund, map_transaction
from app.models.enums import ReconStatus, RefundKind
from app.services.matching.status import compute_recon_status

D = Decimal


def txn(code: str, amount: str, *, fee: str | None = None, ref_type: str = "TXN") -> dict[str, Any]:
    info: dict[str, Any] = {
        "transaction_id": "R-1",
        "transaction_event_code": code,
        "transaction_status": "S",
        "transaction_amount": {"currency_code": "USD", "value": amount},
        "paypal_reference_id": "PAY-1",
        "paypal_reference_id_type": ref_type,
        "transaction_initiation_date": "2026-11-21T10:00:00+0000",
    }
    if fee is not None:
        info["fee_amount"] = {"currency_code": "USD", "value": fee}
    return {"transaction_info": info}


def test_refund_is_mapped() -> None:
    mapped = map_refund(txn("T1107", "-11.00", fee="0.62"))
    assert mapped is not None
    assert mapped["kind"] == RefundKind.REFUND
    assert mapped["amount"] == D("11.00")
    assert mapped["fee_adjustment"] == D("0.62")
    assert mapped["original_external_id"] == "PAY-1"


def test_chargeback_fee_is_a_negative_adjustment() -> None:
    mapped = map_refund(txn("T1201", "-11.00", fee="-20.00"))
    assert mapped is not None
    assert mapped["kind"] == RefundKind.CHARGEBACK
    assert mapped["fee_adjustment"] == D("-20.00")


def test_non_transaction_reference_is_not_linked() -> None:
    mapped = map_refund(txn("T1107", "-5.00", ref_type="ODR"))
    assert mapped is not None
    assert mapped["original_external_id"] is None


def test_unknown_event_code_is_not_a_refund() -> None:
    assert map_refund(txn("T0400", "-50.00")) is None


def test_refund_coded_transactions_never_become_payments() -> None:
    assert map_transaction(txn("T1107", "11.00")) is None
    assert map_transaction(txn("T1107", "-11.00")) is None


def status(gross: str, refunded: str, paypal: str = "PAID") -> tuple[ReconStatus, str]:
    return compute_recon_status(
        invoice_amount=D("10.00"),
        paypal_status=paypal,
        confirmed_total=D(gross),
        refunded_total=D(refunded),
        has_pending=False,
    )


def test_fully_refunded_invoice() -> None:
    assert status("10.00", "10.00")[0] == ReconStatus.REFUNDED


def test_partially_refunded_invoice_is_partial() -> None:
    result, reason = status("10.00", "4.00")
    assert result == ReconStatus.PARTIAL
    assert "4.00 still outstanding" in reason
    assert "(4.00 refunded)" in reason


def test_paid_twice_and_refunded_once_is_paid() -> None:
    assert status("20.00", "10.00")[0] == ReconStatus.PAID


def test_refunds_larger_than_payments_is_an_exception() -> None:
    assert status("10.00", "12.00")[0] == ReconStatus.EXCEPTION


def test_paypal_reports_refund_but_nothing_matched() -> None:
    assert status("0", "0", paypal="REFUNDED")[0] == ReconStatus.EXCEPTION


def test_no_refunds_behaves_as_before() -> None:
    assert status("10.00", "0")[0] == ReconStatus.PAID
    assert status("0", "0", paypal="SENT")[0] == ReconStatus.UNPAID
