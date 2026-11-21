from decimal import Decimal

from app.integrations.paypal.mappers import map_invoice, map_transaction


def test_map_invoice() -> None:
    raw = {
        "id": "INV2-1",
        "status": "PAID",
        "detail": {"invoice_number": "0001", "invoice_date": "2026-11-21"},
        "primary_recipients": [
            {
                "billing_info": {
                    "name": {"given_name": "John", "surname": "Doe"},
                    "email_address": "j@example.com",
                }
            }
        ],
        "amount": {"currency_code": "USD", "value": "11.00"},
    }
    mapped = map_invoice(raw)
    assert mapped["customer_name"] == "John Doe"
    assert mapped["amount"] == Decimal("11.00")


def test_map_transaction_skips_non_positive() -> None:
    detail = {
        "transaction_info": {
            "transaction_id": "T1",
            "transaction_amount": {"currency_code": "USD", "value": "-5.00"},
        }
    }
    assert map_transaction(detail) is None


def test_map_transaction_computes_net() -> None:
    detail = {
        "transaction_info": {
            "transaction_id": "T2",
            "transaction_amount": {"currency_code": "USD", "value": "11.00"},
            "fee_amount": {"currency_code": "USD", "value": "-0.74"},
        }
    }
    mapped = map_transaction(detail)
    assert mapped is not None
    assert mapped["net_amount"] == Decimal("10.26")
