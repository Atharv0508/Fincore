import pytest

from app.services.refresh import should_refresh


@pytest.mark.parametrize(
    ("event_type", "expected"),
    [
        ("INVOICING.INVOICE.PAID", True),
        ("PAYMENT.CAPTURE.COMPLETED", True),
        ("CUSTOMER.DISPUTE.CREATED", False),
        ("", False),
    ],
)
def test_should_refresh(event_type: str, expected: bool) -> None:
    assert should_refresh(event_type) is expected
